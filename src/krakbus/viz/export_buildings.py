"""Budynki LoD1 jako gotowe bryly dla Unity, na terenie z export-terrain.

Wysokosci LoD1 i NMT sa w tym samym ukladzie (EVRF2007-NH), wiec Y = H - height_origin_m
jak w TerrainSurface; wysokosci gruntu nie dodajemy drugi raz. Podstawe obnizamy do
najnizszego wezla NMT pod obrysem (minus margines), zeby na zboczu nie bylo szpary.
Pliki .bin (little-endian): int32 V, int32 Iw, int32 Ir, float32[3V] (x, y, z),
int32[Iw] sciany, int32[Ir] dachy; przod trojkata jak w Unity (zgodnie z ruchem
wskazowek zegara patrzac z zewnatrz), wierzcholki nie sa wspoldzielone miedzy scianami.
"""

import argparse
import hashlib
import json
import logging
import math
from datetime import UTC, datetime
from itertools import pairwise
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.logger import setup_logging
from krakbus.viz.buildings_ground import city_bbox, load_ground
from krakbus.viz.export_terrain import LOCAL_CRS, sha256
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON

log = logging.getLogger(__name__)
ATTRIBUTION = "Budynki 3D LoD1: GUGiK, geoportal.gov.pl"
CONTROL_POINTS = 3


def _facing(tris: np.ndarray, want: np.ndarray) -> np.ndarray:
    """Odwraca trojkaty, ktorych normalna Unity cross(v1 - v0, v2 - v0) nie patrzy w strone want."""
    n = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    # Ujemny iloczyn skalarny oznacza normalną przeciwną do oczekiwanego kierunku.
    flip = (n * want).sum(axis=1) < 0
    tris[flip] = tris[flip][:, [0, 2, 1]]
    return tris


def prism(footprint, *, base_y: float, top_y: float) -> tuple[np.ndarray, np.ndarray]:
    """Tworzy ściany i dach graniastosłupa z obrysu budynku.

    Kierunek obrysów i normalnych uwzględnia wnętrza dziedzińców oraz kolejność
    wierzchołków oczekiwaną przez Unity.

    Args:
        footprint: Geometria wielokątowa w lokalnych x, z, z otworami.
        base_y: Lokalna wysokość podstawy w metrach.
        top_y: Lokalna wysokość dachu w metrach.

    Returns:
        Para tablic trójkątów ścian i dachu, każda o kształcie (n, 3, 3).
    """
    import shapely

    walls = []
    for poly in shapely.get_parts(footprint):
        # Obrys przeciwnie do zegara, otwory zgodnie: bryla zawsze po lewej stronie krawedzi.
        poly = shapely.orient_polygons(poly, exterior_cw=False)
        for ring in [poly.exterior, *poly.interiors]:
            xz = np.asarray(ring.coords)[:, :2]
            for (ax, az), (bx, bz) in pairwise(xz):
                if math.hypot(bx - ax, bz - az) < 1e-6:
                    continue
                a0, a1 = (ax, base_y, az), (ax, top_y, az)
                b0, b1 = (bx, base_y, bz), (bx, top_y, bz)
                out = np.array([bz - az, 0.0, ax - bx])
                quad = np.array([[a0, a1, b1], [a0, b1, b0]], dtype=float)
                walls.append(_facing(quad, out))
    triangles = shapely.get_parts(shapely.constrained_delaunay_triangles(footprint))
    flat = shapely.get_coordinates(shapely.get_exterior_ring(triangles)).reshape(
        -1, 4, 2
    )
    roof = np.zeros((len(flat), 3, 3))
    roof[..., 0], roof[..., 1], roof[..., 2] = flat[:, :3, 0], top_y, flat[:, :3, 1]
    walls = np.concatenate(walls) if walls else np.zeros((0, 3, 3))
    return walls, _facing(roof, np.array([0.0, 1.0, 0.0]))


def pack_mesh(walls: np.ndarray, roof: np.ndarray):
    """Pakuje ściany i dach do formatu binarnego Unity.

    Args:
        walls: Trójkąty ścian (n, 3, 3) w lokalnych metrach.
        roof: Trójkąty dachu (m, 3, 3) w lokalnych metrach.

    Returns:
        Wierzchołki float32 (k, 3) i oddzielne indeksy int32 ścian oraz dachu,
        little-endian.
    """
    vertices = np.concatenate([walls, roof]).reshape(-1, 3).astype("<f4")
    n = 3 * len(walls)
    return vertices, np.arange(n, dtype="<i4"), np.arange(n, len(vertices), dtype="<i4")


def write_mesh(path: Path, vertices, wall_indices, roof_indices) -> None:
    """Zapisuje nagłówek, wierzchołki i indeksy brył.

    Args:
        path: Plik docelowy siatki.
        vertices: Wierzchołki (n, 3) w metrach.
        wall_indices: Płaskie indeksy trójkątów ścian.
        roof_indices: Płaskie indeksy trójkątów dachu.
    """
    with Path(path).open("wb") as f:
        np.array(
            [len(vertices), len(wall_indices), len(roof_indices)], dtype="<i4"
        ).tofile(f)
        np.asarray(vertices, dtype="<f4").tofile(f)
        np.asarray(wall_indices, dtype="<i4").tofile(f)
        np.asarray(roof_indices, dtype="<i4").tofile(f)


def read_mesh(path: Path):
    """Odczytuje binarną siatkę ścian i dachu.

    Args:
        path: Plik binarny zapisany przez write_mesh.

    Returns:
        Wierzchołki (n, 3) oraz tablice indeksów ścian i dachu.
    """
    data = Path(path).read_bytes()
    nv, nw, nr = np.frombuffer(data, dtype="<i4", count=3)
    vertices = np.frombuffer(data, dtype="<f4", count=3 * nv, offset=12).reshape(-1, 3)
    offset = 12 + 12 * nv
    walls = np.frombuffer(data, dtype="<i4", count=nw, offset=offset)
    roof = np.frombuffer(data, dtype="<i4", count=nr, offset=offset + 4 * nw)
    return vertices, walls, roof


def _to_local(geoms):
    import shapely
    from rasterio.warp import transform

    def project(coords):
        x, z = transform("EPSG:2180", LOCAL_CRS, coords[:, 0], coords[:, 1])
        return np.column_stack([x, z])

    return shapely.transform(np.asarray(geoms, dtype=object), project)


def export_buildings(
    buildings,
    out: Path,
    *,
    terrain_manifest: Path | None,
    bbox_2180,
    source: dict,
    sheets: list[str],
    crossing_bbox_edge: int,
    tile_size_m: float,
    base_margin_m: float,
    city_manifest: Path | None = None,
    rendering: dict | None = None,
) -> dict:
    """Eksportuje budynki osadzone na zweryfikowanej powierzchni.

    Args:
        buildings: Rekordy LoD1 z obrysami i wysokościami.
        out: Katalog docelowy paczki buildings.json.
        terrain_manifest: Manifest wycinka albo None przy eksporcie miasta.
        bbox_2180: Obszar wyboru [xmin, ymin, xmax, ymax] w EPSG:2180.
        source: Metadane pochodzenia pobranego zbioru.
        sheets: Nazwy wykorzystanych arkuszy GML.
        crossing_bbox_edge: Liczba pominiętych obiektów przecinających granicę wyboru.
        tile_size_m: Rozmiar grupujących kafelków brył w metrach.
        base_margin_m: Margines obniżenia podstawy względem NMT w metrach.
        city_manifest: Opcjonalny manifest miasta powiązany z siatkami.
        rendering: Opcjonalne cztery progi widoczności, cieni, histerezy i interwału.

    Returns:
        Manifest opublikowanej paczki z licznikami, SHA i odniesieniem do podłoża.

    Raises:
        ValueError: Polityka rendering albo dane podłoża są niepoprawne.
    """
    import shapely

    if rendering is not None:
        keys = {
            "visibility_screen_height",
            "shadow_screen_height",
            "hysteresis_ratio",
            "update_interval_s",
        }
        if not isinstance(rendering, dict) or set(rendering) != keys:
            raise ValueError("rendering: wymagane cztery ustawienia widocznosci")
        if any(
            isinstance(v, bool)
            or not isinstance(v, (int, float))
            or not math.isfinite(v)
            for v in rendering.values()
        ):
            raise ValueError("rendering: ustawienia musza byc skonczonymi liczbami")
        if not (
            0
            < rendering["visibility_screen_height"]
            < rendering["shadow_screen_height"]
            <= 1
            and 0 < rendering["hysteresis_ratio"] < 1
            and 0 < rendering["update_interval_s"] <= 1
        ):
            raise ValueError("rendering: nieprawidlowe progi, histereza lub interwal")

    ground_source = load_ground(terrain_manifest, bbox_2180, city_manifest)
    rect, origin_h = ground_source.rect, ground_source.height_origin
    terrain_sha = ground_source.digest
    area = ground_source.area

    counts = {
        "in_bbox": len(buildings),
        "crossing_bbox_edge": crossing_bbox_edge,
        "skipped_nodata": 0,
        "skipped_outside_terrain": 0,
        "exported": 0,
        "with_courtyards": 0,
    }
    tiles: dict[tuple[int, int], list] = {}
    kept = []
    local = _to_local([b.footprint for b in buildings]) if buildings else []
    for b, poly in zip(buildings, local):
        if not area.covers(poly):
            counts["skipped_outside_terrain"] += 1
            continue
        ground = ground_source.minimum(poly)
        if ground is None:
            counts["skipped_nodata"] += 1
            continue
        base_y = min(b.base_m, ground) - base_margin_m - origin_h
        walls, roof = prism(poly, base_y=base_y, top_y=b.top_m - origin_h)
        centre = poly.centroid
        tile = (
            math.floor((centre.x - rect[0]) / tile_size_m),
            math.floor((centre.y - rect[1]) / tile_size_m),
        )
        tiles.setdefault(tile, []).append((walls, roof))
        counts["exported"] += 1
        counts["with_courtyards"] += any(p.interiors for p in shapely.get_parts(poly))
        kept.append((b, poly))

    meshes = []
    for tile in sorted(tiles):
        parts = tiles[tile]
        walls = np.concatenate([w for w, _ in parts])
        roof = np.concatenate([r for _, r in parts])
        meshes.append((list(tile), len(parts), *pack_mesh(walls, roof)))

    params = [source.get("sha256"), terrain_sha, tile_size_m, base_margin_m]
    content = hashlib.sha256(json.dumps(params, sort_keys=True).encode())
    for tile, _, vertices, wall_idx, roof_idx in meshes:
        content.update(f"{tile}".encode())
        for array in (vertices, wall_idx, roof_idx):
            content.update(array.tobytes())
    generation = content.hexdigest()[:16]

    control = []
    for b, poly in sorted(kept, key=lambda item: -item[1].area)[:CONTROL_POINTS]:
        centre, centre_2180 = poly.centroid, b.footprint.centroid
        control.append(
            {
                "building_id": b.building_id,
                "easting": centre_2180.x,
                "northing": centre_2180.y,
                "x": centre.x,
                "z": centre.y,
                "roof_y": b.top_m - origin_h,
                "height_m": b.measured_height_m,
            }
        )

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "local_rect": dict(zip(("x_min", "z_min", "x_max", "z_max"), map(float, rect))),
        "source_bbox": list(bbox_2180),
        "surface_kind": ground_source.kind,
        (
            "city_manifest_sha256" if city_manifest else "terrain_manifest_sha256"
        ): terrain_sha,
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": origin_h,
        "tile_size_m": tile_size_m,
        "base_margin_m": base_margin_m,
        "source": source | {"sheets": sheets},
        "attribution": ATTRIBUTION,
        "license": "CC BY 4.0",
        "counts": counts,
        "control_points": control,
        "meshes": [],
        "created_at_utc": datetime.now(UTC).isoformat(),
    }
    if rendering is not None:
        manifest["rendering"] = dict(rendering)
    with TemporaryDirectory(dir=out, prefix=".staging-") as temp:
        stage = Path(temp)
        for tile, count, vertices, wall_idx, roof_idx in meshes:
            name = f"buildings_{generation}_{tile[0]}_{tile[1]}.bin"
            write_mesh(stage / name, vertices, wall_idx, roof_idx)
            manifest["meshes"].append(
                {
                    "tile": tile,
                    "file": name,
                    "buildings": count,
                    "vertices": len(vertices),
                    "wall_indices": len(wall_idx),
                    "roof_indices": len(roof_idx),
                    "sha256": sha256(stage / name),
                }
            )
        (stage / "buildings.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        for entry in manifest["meshes"]:
            (stage / entry["file"]).replace(out / entry["file"])
        (stage / "buildings.json").replace(out / "buildings.json")
    current = {e["file"] for e in manifest["meshes"]}
    for stale in out.glob("buildings_*.bin"):
        if stale.name not in current:
            stale.unlink()
    log.info(
        "Eksport budynkow %s: %d budynkow w %d kafelkach, generacja %s, pominiete %s",
        out,
        counts["exported"],
        len(meshes),
        generation,
        {k: v for k, v in counts.items() if k.startswith(("skipped", "crossing"))},
    )
    return manifest


def main():
    """Uruchamia CLI export buildings."""
    from krakbus.ingest.lod1 import ensure_zip, read_buildings

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--gml-dir",
        type=Path,
        help="istniejace rozpakowane arkusze LoD1; bez pobierania ZIP",
    )
    parser.add_argument(
        "--city-manifest",
        type=Path,
        help="city.json zamiast pojedynczego terrain.json; wymaga --out",
    )
    parser.add_argument(
        "--refresh", action="store_true", help="pobierz archiwum ponownie"
    )
    args = parser.parse_args()
    setup_logging()
    config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    settings, bbox = config["unity_buildings"], config["unity_terrain"]["bbox"]
    try:
        if args.city_manifest:
            if args.out is None:
                raise ValueError("--city-manifest wymaga osobnego --out")
            bbox = city_bbox(args.city_manifest)
        if args.gml_dir:
            archive = args.gml_dir
            files = sorted(archive.glob("*.gml"))
            if not files:
                raise ValueError("Brak arkuszy GML w --gml-dir")
            entries = [
                {"file": p.name, "sha256": sha256(p), "bytes": p.stat().st_size}
                for p in files
            ]
            source = {
                "kind": "directory",
                "directory": str(archive),
                "files": entries,
                "sha256": hashlib.sha256(
                    json.dumps(entries, sort_keys=True).encode()
                ).hexdigest(),
                "bytes": sum(e["bytes"] for e in entries),
            }
        else:
            archive = Path(settings["zip_path"])
            source = ensure_zip(
                settings["url"],
                archive,
                expected_sha256=settings.get("zip_sha256"),
                refresh=args.refresh,
            )
        buildings, stats = read_buildings(archive, bbox)
        export_buildings(
            buildings,
            args.out or Path(settings["output_dir"]),
            terrain_manifest=None
            if args.city_manifest
            else Path(settings["terrain_manifest"]),
            city_manifest=args.city_manifest,
            bbox_2180=bbox,
            source=source | {"dataset": settings["dataset"]},
            sheets=stats["sheets"],
            crossing_bbox_edge=stats["crossing_bbox_edge"],
            tile_size_m=settings["tile_size_m"],
            base_margin_m=settings["base_margin_m"],
            rendering=settings.get("rendering"),
        )
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(1, f"export-buildings: {exc}\n")


if __name__ == "__main__":
    main()
