"""Build and check an offline city bundle without replacing a working partial run."""

import argparse
import hashlib
import json
import logging
import shutil
from importlib.metadata import version
from pathlib import Path

from krakbus.config import DEFAULT_CONFIG
from krakbus.ingest.osm import ensure_pbf, load_snapshot
from krakbus.logger import setup_logging
from krakbus.viz.city.boundary import plan_city, read_city_boundary
from krakbus.viz.city.bridges import export_bridge_profiles, make_height_sampler
from krakbus.viz.city.bundle import (
    check_coverage,
    load_complete,
    publish_city,
    work_identity,
)
from krakbus.viz.city.layers import FeatureIndex, export_osm_tile
from krakbus.viz.city.model import load_city_settings
from krakbus.viz.city.rasters import export_raster_tile, prepare_sources
from krakbus.viz.export_terrain import sha256
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON

log = logging.getLogger(__name__)


def main():
    """Uruchamia CLI miasta: cli."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument(
        "--stage",
        choices=["plan", "fetch", "export", "check", "overview", "all"],
        default="all",
    )
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--tile", action="append")
    args = parser.parse_args()
    setup_logging()
    try:
        execute(load_city_settings(args.config), args.stage, args.resume, args.tile)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"export-city: {exc}\n")


def exporter_dependencies(settings: dict, sources: dict) -> dict:
    """Zbiera fingerprint kodu, bibliotek, sieci i rastrów.

    Args:
        settings: Konfiguracja miasta z lokalizacją sieci.
        sources: Źródła NMT i ortofotomapy według kafelków.

    Returns:
        Kontrakt SHA wejść i wersji zależności wymagany do bezpiecznego wznowienia.
    """
    network_path = Path(
        settings.get("network_file", "unity/Assets/StreamingAssets/data/network.json")
    )
    package = Path(__file__).resolve().parent
    code_files = list(package.glob("*.py")) + [
        package.parent / name
        for name in ("export_terrain.py", "export_osm.py", "osm_layers.py", "geo.py")
    ]
    code_files += [
        package.parents[1] / "ingest" / name for name in ("geoportal.py", "osm.py")
    ]
    result = {
        "files_sha256": {
            str(p.relative_to(package.parents[2])): sha256(p) for p in code_files
        },
        "dependencies": {
            name: version(name) for name in ("rasterio", "shapely", "numpy", "osmium")
        },
        "network_sha256": sha256(network_path),
    }
    result["sources_sha256"] = {
        str(p): sha256(Path(p))
        for tile in sources.values()
        for paths in tile.values()
        for p in paths
    }
    return result


def execute(
    settings: dict, stage: str, resume: bool = False, tile_ids: list[str] | None = None
) -> dict:
    """Wykonuje wybrany etap przygotowania paczki miasta.

    Args:
        settings: Zweryfikowana konfiguracja miasta i źródeł.
        stage: Etap plan/fetch/export/check/overview/all.
        resume: Czy próbować użyć zgodnych artefaktów istniejącej pracy.
        tile_ids: Opcjonalny wybór kafelków do próby częściowej.

    Returns:
        Plan, źródła, raport kontroli albo manifest zależnie od etapu.

    Raises:
        ValueError: Wybór, kontrakt wznowienia, dane lub kompletność są niepoprawne.
    """
    source_root, destination = (
        Path(settings["source_dir"]),
        Path(settings["output_dir"]),
    )
    if stage == "overview":
        from krakbus.viz.city.overview import bake_bundle

        return bake_bundle(destination, settings.get("overview_texture_size", 256))
    source_root.mkdir(parents=True, exist_ok=True)
    if stage == "check":
        manifest = json.loads((destination / "city.json").read_text())
        result = check_coverage(manifest, destination / manifest["generation"])
        log.info("Pokrycie miasta: %s", result)
        if not result["complete"]:
            raise ValueError("Niekompletne pokrycie miasta")
        return result
    osm = settings["osm_settings"]
    pbf = Path(osm["pbf_path"])
    pbf_meta = ensure_pbf(osm["pbf_url"], pbf, expected_sha256=osm.get("pbf_sha256"))
    boundary_path = source_root / "boundary.json"
    if boundary_path.exists():
        boundary = json.loads(boundary_path.read_text())
        if boundary.get("pbf_sha256") != pbf_meta["sha256"]:
            boundary = read_city_boundary(pbf)
    else:
        boundary = read_city_boundary(pbf)
    boundary_path.write_text(json.dumps(boundary, ensure_ascii=False, indent=2))
    plan = plan_city(boundary, settings)
    (source_root / "plan.json").write_text(
        json.dumps(plan, ensure_ascii=False, indent=2)
    )
    log.info(
        "Krakow relacja %s: %d kafelkow, bbox %s",
        boundary["id"],
        len(plan["tiles"]),
        plan["local_rect"],
    )
    if tile_ids:
        original = len(plan["tiles"])
        plan["tiles"] = [t for t in plan["tiles"] if t["id"] in tile_ids]
        if len(plan["tiles"]) != len(set(tile_ids)):
            raise ValueError("Nieznany identyfikator kafelka")
        log.info("Eksport testowy: %d/%d kafelkow", len(plan["tiles"]), original)
    if stage == "plan":
        return plan
    identity = work_identity(settings, boundary["pbf_sha256"], tile_ids)
    if resume and not tile_ids and stage in ("export", "all"):
        cached_sources = source_root / "sources.json"
        dependencies = (
            exporter_dependencies(settings, json.loads(cached_sources.read_text()))
            if cached_sources.is_file()
            else {}
        )
        complete = load_complete(
            destination, identity, settings["runtime"], dependencies
        )
        if complete is not None:
            log.info(
                "Kompletna paczka miasta ma poprawne SHA; wznowienie bez ponownego eksportu"
            )
            return complete
    if stage in ("fetch", "all"):
        sources = prepare_sources(plan, settings)
    else:
        sources = json.loads((source_root / "sources.json").read_text())
    if stage == "fetch":
        return sources
    current = exporter_dependencies(settings, sources)
    geometry_keys = {
        k: v
        for k, v in current["files_sha256"].items()
        if not k.endswith(("city/cli.py", "city/bundle.py"))
    }
    build = {
        "identity": identity,
        "geometry": geometry_keys,
        "dependencies": current["dependencies"],
    }
    token = hashlib.sha256(json.dumps(build, sort_keys=True).encode()).hexdigest()[:16]
    work = destination / (".staging-" + token)
    if resume:
        for candidate in destination.glob(".staging-*"):
            metadata = candidate / "build.json"
            if metadata.is_file() and json.loads(metadata.read_text()) == build:
                work = candidate
                break
    if work.exists() and not resume:
        raise ValueError("Istnieje eksport roboczy; uzyj --resume")
    # Reuse verified tile artifacts when only publication code/network metadata changed.
    # Raster identities still rehash sources below; changed geometry code/dependencies rebuilds.
    previous_index = destination / "city.json"
    if resume and not work.exists() and previous_index.is_file():
        previous = json.loads(previous_index.read_text())
        old = previous.get("exporter", {})
        geometry_keys = {
            k: v
            for k, v in current["files_sha256"].items()
            if not k.endswith(("city/cli.py", "city/bundle.py"))
        }
        if (
            previous.get("build_identity") == identity
            and old.get("dependencies") == current["dependencies"]
            and all(
                old.get("files_sha256", {}).get(k) == v
                for k, v in geometry_keys.items()
            )
        ):
            shutil.copytree(
                destination / previous["generation"], work, copy_function=shutil.copy2
            )
    work.mkdir(parents=True, exist_ok=True)
    (work / "build.json").unlink(missing_ok=True)
    (work / "build.json").write_text(json.dumps(build))
    features, snapshot = load_snapshot(
        pbf_meta | {"path": str(pbf)},
        plan["source_bbox"],
        Path(settings["snapshot_dir"]),
    )
    index = FeatureIndex(features)
    tiles = []
    for i, tile in enumerate(plan["tiles"]):
        raster = export_raster_tile(tile, sources[tile["id"]], settings, work)
        completed = work / tile["id"] / "tile.json"
        if resume and completed.exists():
            saved = json.loads(completed.read_text())
            if saved.get("identity") == raster["identity"]:
                try:
                    # Validate mesh hashes as well, even when only the raster stayed unchanged.
                    from krakbus.viz.city.rasters import file_info

                    if all(
                        (work / p).is_file() and file_info(work / p) == v
                        for l in saved["levels"]
                        for p, v in l["files"].items()
                    ):
                        tiles.append(saved)
                        continue
                except OSError:
                    pass
        layers = export_osm_tile(
            tile, index.query(tile["rect"]), raster, settings, work
        )
        for r, o in zip(raster["levels"], layers, strict=True):
            r["osm"] = o["osm"]
            r["files"].update(o["files"])
            for field in ("map_texture", "map_texture_size"):
                if field in o:
                    r[field] = o[field]
        completed.write_text(json.dumps(raster, indent=2))
        tiles.append(raster)
        log.info("Eksport miasta: %d/%d (%s)", i + 1, len(plan["tiles"]), tile["id"])
    manifest = {k: v for k, v in plan.items() if k != "tiles"} | {
        "schema_version": 1,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": settings["height_origin_m"],
        "levels": settings["levels"],
        "runtime": settings["runtime"],
        "tiles": tiles,
        "complete": not tile_ids,
        "snapshot": snapshot,
        "build_identity": identity,
    }
    network_path = Path(
        settings.get("network_file", "unity/Assets/StreamingAssets/data/network.json")
    )
    if not network_path.is_file():
        raise ValueError(f"Brak sieci replayu do profili mostow: {network_path}")
    export_bridge_profiles(
        json.loads(network_path.read_text()),
        features,
        make_height_sampler(manifest, work),
        work / "bridges.json",
        height_origin_m=settings["height_origin_m"],
    )
    from krakbus.viz.city.rasters import file_info

    manifest["bridges_file"] = "bridges.json"
    manifest["extra_files"] = {"bridges.json": file_info(work / "bridges.json")}
    provenance = {}
    for tile in plan["tiles"]:
        provenance[tile["id"]] = {
            layer: [json.loads(Path(p).with_suffix(".json").read_text()) for p in paths]
            for layer, paths in sources[tile["id"]].items()
        }
    (work / "sources-provenance.json").write_text(json.dumps(provenance, indent=2))
    manifest["extra_files"]["sources-provenance.json"] = file_info(
        work / "sources-provenance.json"
    )
    manifest["exporter"] = exporter_dependencies(settings, sources)
    report = check_coverage(manifest, work)
    (work / "coverage.json").write_text(json.dumps(report, indent=2))
    (work / "city.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2))
    if tile_ids:
        log.info("Testowa paczka w %s; bez podmiany pelnego indeksu", work)
        return manifest
    return publish_city(work, destination)


if __name__ == "__main__":
    main()
