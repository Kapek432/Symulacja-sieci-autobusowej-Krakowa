"""Extract a standalone route corridor from an existing offline city bundle."""

import argparse
import copy
import json
import logging
import math
import shutil
import tempfile
from pathlib import Path

import numpy as np
import shapely
from shapely.geometry import mapping

from krakbus.config import DEFAULT_CONFIG
from krakbus.logger import setup_logging
from krakbus.viz.city.bundle import check_coverage, publish_city
from krakbus.viz.city.model import load_city_settings, safe_path, validate_city_manifest
from krakbus.viz.export_terrain import sha256

log = logging.getLogger(__name__)


def export_corridor(
    source: Path, network: Path, destination: Path, route: str, margin_m: float
) -> dict:
    """Wydziela samodzielny korytarz linii z istniejącej paczki miasta.

    Args:
        source: Katalog kompletnej paczki źródłowej.
        network: Plik network.json zgodny z origin miasta.
        destination: Osobny katalog docelowy.
        route: Identyfikator wybranej linii.
        margin_m: Dodatni promień bufora wokół trasy w metrach.

    Returns:
        Opublikowany manifest wycinka.

    Raises:
        ValueError: Origin, geometria, margines, pokrycie lub katalog docelowy są
            niezgodne.
    """
    source, network, destination = Path(source), Path(network), Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError("Wycinek wymaga osobnego katalogu docelowego")
    if not math.isfinite(margin_m) or margin_m <= 0:
        raise ValueError("Margines musi byc dodatni i skonczony")
    manifest = validate_city_manifest(json.loads((source / "city.json").read_text()))
    net = json.loads(network.read_text())
    origin = net["meta"]["origin"]
    if any(
        not math.isfinite(origin[k]) or abs(origin[k] - manifest["origin"][k]) > 1e-7
        for k in ("lat", "lon")
    ):
        raise ValueError("Niezgodny origin sieci i miasta")
    lines = []
    for segment in net["segments"]:
        if route not in segment["routes"]:
            continue
        points = np.asarray(segment["points"], dtype=float)
        if len(points) < 4 or len(points) % 2 or not np.isfinite(points).all():
            raise ValueError("Niepoprawna geometria trasy")
        lines.append(shapely.LineString(points.reshape(-1, 2)))
    if not lines:
        raise ValueError("Brak geometrii wskazanej linii")
    boundary = shapely.union_all(lines).buffer(margin_m)
    selected = [
        t for t in manifest["tiles"] if boundary.intersects(shapely.box(*t["rect"]))
    ]
    if not selected:
        raise ValueError("Trasa poza mapa")
    result = copy.deepcopy(manifest)
    result.pop("generation", None)
    result.pop("boundary", None)
    result.pop("source_bbox", None)
    result["tiles"] = selected
    rectangles = shapely.union_all([shapely.box(*t["rect"]) for t in selected])
    result["local_rect"] = list(rectangles.bounds)
    result["boundary_local"] = mapping(boundary)
    result["corridor"] = {
        "route": route,
        "margin_m": margin_m,
        "network_sha256": sha256(network),
        "source_manifest_sha256": sha256(source / "city.json"),
        "source_generation": manifest["generation"],
    }
    root = source / safe_path(manifest["generation"])
    coverage = check_coverage(result, root)
    if not coverage["complete"]:
        raise ValueError("Brak pelnego pokrycia trasy z marginesem")
    result["corridor"]["coverage"] = coverage
    result["complete"] = True
    result.pop("build_identity", None)
    destination.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".corridor-", dir=destination) as temp:
        work = Path(temp) / "bundle"
        work.mkdir()
        names = set(result.get("extra_files", {}))
        for tile in selected:
            for level in tile["levels"]:
                names.update(level["files"])
        for name in sorted(names):
            target = work / safe_path(name)
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, target)
        (work / "city.json").write_text(
            json.dumps(result, ensure_ascii=False, indent=2)
        )
        return publish_city(work, destination)


def main():
    """Uruchamia CLI miasta: corridor."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--city", type=Path, required=True)
    parser.add_argument("--network", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--route", required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--margin-m", type=float)
    args = parser.parse_args()
    setup_logging()
    margin = args.margin_m
    if margin is None:
        margin = load_city_settings(args.config)["corridor_margin_m"]
    try:
        result = export_corridor(args.city, args.network, args.out, args.route, margin)
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"export-city-corridor: {exc}\n")
    log.info(
        "Wycinek linii %s: %d kafelkow, %s",
        args.route,
        len(result["tiles"]),
        result["local_rect"],
    )


if __name__ == "__main__":
    main()
