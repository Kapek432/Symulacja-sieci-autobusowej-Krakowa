"""Warstwy OSM jako gotowe siatki dla Unity, osadzane tam na terenie z export-terrain.

Kazdy trojkat miesci sie w jednym trojkacie siatki terenu (przekatna SW-NE),
wiec po nadaniu wysokosci z samplera lezy dokladnie na terenie. Pliki .bin
(little-endian): int32 V, int32 I, float32[2V] (x, z), int32[I]; trojkaty
zgodnie z ruchem wskazowek zegara patrzac z gory, jak siatka TerrainView.
"""

import argparse
import hashlib
import json
import logging
import math
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.logger import setup_logging
from krakbus.viz.export_terrain import sha256
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON
from krakbus.viz.osm_layers import LAYERS, build_layers

log = logging.getLogger(__name__)
ATTRIBUTION = "© OpenStreetMap contributors"
SNAPSHOT_FIELDS = (
    "url",
    "data_timestamp",
    "downloaded_at_utc",
    "pbf_sha256",
    "features_sha256",
)


def _polygons(geoms) -> list:
    import shapely

    return [
        p
        for g in shapely.get_parts(np.atleast_1d(geoms))
        for p in shapely.get_parts(g)
        if p.geom_type == "Polygon" and p.area > 1e-9
    ]


def _half_cells(xs: np.ndarray, z: float, sx: float, sz: float):
    """Dwa trojkaty kazdej komorki, podzielonej przekatna SW-NE jak siatka terenu w Unity."""
    import shapely

    sw = np.column_stack([xs, np.full_like(xs, z)])
    se, ne, nw = sw + [sx, 0], sw + [sx, sz], sw + [0, sz]
    rings = np.concatenate(
        [np.stack([sw, se, ne, sw], axis=1), np.stack([sw, ne, nw, sw], axis=1)]
    )
    return shapely.polygons(rings)


def triangulate(geom, *, rect, step) -> np.ndarray:
    """Dzieli warstwę na trójkąty zgodne z przekątnymi siatki terenu.

    Args:
        geom: Geometria powierzchniowa w lokalnych x, z.
        rect: Granice terenu (xmin, zmin, xmax, zmax) w metrach.
        step: Krok siatki: skalar albo para (sx, sz) w metrach.

    Returns:
        Tablica (n, 3, 2) trójkątów, każdy wewnątrz jednego trójkąta NMT.
    """
    import shapely

    sx, sz = (step, step) if np.isscalar(step) else step
    x0, z0, x1, z1 = rect
    nx = math.ceil((x1 - x0) / sx - 1e-9)
    nz = math.ceil((z1 - z0) / sz - 1e-9)
    pieces = []
    for poly in _polygons(shapely.intersection(geom, shapely.box(*rect))):
        bx0, bz0, bx1, bz1 = poly.bounds
        c0 = max(0, math.floor((bx0 - x0) / sx))
        c1 = min(nx, math.ceil((bx1 - x0) / sx))
        cols = np.arange(c0, c1)
        r0 = max(0, math.floor((bz0 - z0) / sz))
        for row in range(r0, min(nz, math.ceil((bz1 - z0) / sz))):
            zr0, zr1 = z0 + row * sz, z0 + (row + 1) * sz
            # Najpierw pas wiersza, potem komorki: przyciecie duzej sieci ulic
            # do kazdej z ~66 tys. komorek osobno byloby bardzo wolne.
            strip = shapely.intersection(
                poly, shapely.box(x0 + c0 * sx, zr0, x0 + c1 * sx, zr1)
            )
            if strip.is_empty:
                continue
            cells = _half_cells(x0 + cols * sx, zr0, sx, sz)
            pieces.extend(_polygons(shapely.intersection(strip, cells)))
    if not pieces:
        return np.zeros((0, 3, 2))
    triangles = shapely.get_parts(
        shapely.constrained_delaunay_triangles(np.array(pieces))
    )
    coords = shapely.get_coordinates(shapely.get_exterior_ring(triangles))
    return coords.reshape(-1, 4, 2)[:, :3]


def _signed_area(t: np.ndarray) -> np.ndarray:
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    return 0.5 * (
        (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
        - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    )


def pack_mesh(tris: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Łączy wspólne wierzchołki i orientuje indeksy dla Unity.

    Zaokrąglenie do 1 mm jest kluczem deduplikacji, nie zmianą rozdzielczości terenu.

    Args:
        tris: Trójkąty (n, 3, 2) w metrach.

    Returns:
        Wierzchołki float32 (k, 2) i płaskie indeksy int32, little-endian.
    """
    keys = np.round(np.asarray(tris, dtype=float).reshape(-1, 2) * 1000).astype(
        np.int64
    )
    unique, inverse = np.unique(keys, axis=0, return_inverse=True)
    vertices = (unique / 1000).astype("<f4")
    faces = inverse.reshape(-1, 3)
    area = _signed_area(unique[faces] / 1000)
    faces = faces[np.abs(area) > 1e-9]
    ccw = _signed_area(unique[faces] / 1000) > 0
    faces[ccw] = faces[ccw][:, [0, 2, 1]]
    return vertices, faces.reshape(-1).astype("<i4")


def write_mesh(path: Path, vertices, indices) -> None:
    """Zapisuje binarne współrzędne x, z i indeksy warstwy.

    Args:
        path: Plik docelowy.
        vertices: Wierzchołki (n, 2) w metrach.
        indices: Płaskie indeksy trójkątów.
    """
    with Path(path).open("wb") as f:
        np.array([len(vertices), len(indices)], dtype="<i4").tofile(f)
        np.asarray(vertices, dtype="<f4").tofile(f)
        np.asarray(indices, dtype="<i4").tofile(f)


def read_mesh(path: Path) -> tuple[np.ndarray, np.ndarray]:
    """Odczytuje binarną warstwę OSM.

    Args:
        path: Plik w formacie write_mesh.

    Returns:
        Wierzchołki (n, 2) i płaskie indeksy trójkątów.
    """
    data = Path(path).read_bytes()
    nv, ni = np.frombuffer(data, dtype="<i4", count=2)
    vertices = np.frombuffer(data, dtype="<f4", count=2 * nv, offset=8).reshape(-1, 2)
    indices = np.frombuffer(data, dtype="<i4", count=ni, offset=8 + 8 * nv)
    return vertices, indices


def _load_terrain(path: Path, bbox_2180) -> dict:
    path = Path(path)
    if not path.exists():
        raise ValueError(
            f"Brak {path}; najpierw uruchom uv run --group geodata export-terrain"
        )
    terrain = json.loads(path.read_text(encoding="utf-8"))
    origin = terrain.get("origin", {})
    if (
        abs(origin.get("lat", 0) - ORIGIN_LAT) > 1e-9
        or abs(origin.get("lon", 0) - ORIGIN_LON) > 1e-9
    ):
        raise ValueError(f"origin terenu {origin} niezgodny z ukladem replayu")
    if [float(v) for v in terrain.get("source_bbox", [])] != [
        float(v) for v in bbox_2180
    ]:
        raise ValueError(
            f"bbox terenu {terrain.get('source_bbox')} niezgodny z unity_terrain.bbox {list(bbox_2180)}"
        )
    return terrain


def export_osm(
    features,
    out: Path,
    *,
    terrain_manifest: Path,
    bbox_2180,
    snapshot: dict,
    tile_size_m: float,
    widths: dict[str, float],
    lane_width_m: float,
    casing_m: float,
) -> dict:
    """Publikuje warstwy OSM zgodne z tożsamością terenu.

    Args:
        features: Obiekty snapshotu OSM.
        out: Katalog paczki wynikowej.
        terrain_manifest: Manifest podłoża terrain.json.
        bbox_2180: Oczekiwany prostokąt terenu w EPSG:2180.
        snapshot: Metadane pochodzenia obiektów OSM.
        tile_size_m: Rozmiar grup siatek w metrach.
        widths: Szerokości dróg według klas w metrach.
        lane_width_m: Domyślna szerokość pasa w metrach.
        casing_m: Szerokość obwódki drogi w metrach.

    Returns:
        Manifest osm.json z siatkami, licznikami i SHA terenu.
    """
    terrain = _load_terrain(terrain_manifest, bbox_2180)
    rect = (terrain["x_min"], terrain["z_min"], terrain["x_max"], terrain["z_max"])
    n = terrain["grid_size"] - 1
    step = ((rect[2] - rect[0]) / n, (rect[3] - rect[1]) / n)
    terrain_sha = sha256(Path(terrain_manifest))
    layers = build_layers(
        features, widths=widths, lane_width_m=lane_width_m, casing_m=casing_m
    )

    meshes = []
    for layer in LAYERS:
        tris = triangulate(layers[layer], rect=rect, step=step)
        if not len(tris):
            continue
        centre = tris.mean(axis=1)
        tiles = np.floor((centre - [rect[0], rect[1]]) / tile_size_m).astype(int)
        for tile in np.unique(tiles, axis=0):
            mask = (tiles == tile).all(axis=1)
            vertices, indices = pack_mesh(tris[mask])
            if len(indices):
                meshes.append((layer, [int(tile[0]), int(tile[1])], vertices, indices))
        log.info("Warstwa %s: %d trojkatow", layer, len(tris))

    params = [
        snapshot["features_sha256"],
        terrain_sha,
        tile_size_m,
        widths,
        lane_width_m,
        casing_m,
    ]
    content = hashlib.sha256(json.dumps(params, sort_keys=True).encode())
    for layer, tile, vertices, indices in meshes:
        content.update(f"{layer}{tile}".encode())
        content.update(vertices.tobytes())
        content.update(indices.tobytes())
    generation = content.hexdigest()[:16]

    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    manifest = {
        "schema_version": 1,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "local_rect": dict(zip(("x_min", "z_min", "x_max", "z_max"), map(float, rect))),
        "source_bbox": list(bbox_2180),
        "terrain_manifest_sha256": terrain_sha,
        "grid_step_m": list(step),
        "tile_size_m": tile_size_m,
        "snapshot": {k: snapshot.get(k) for k in SNAPSHOT_FIELDS},
        "attribution": ATTRIBUTION,
        "license": "ODbL 1.0",
        "layers": list(LAYERS),
        "widths_m": widths,
        "lane_width_m": lane_width_m,
        "casing_m": casing_m,
        "meshes": [],
        "created_at_utc": datetime.now(UTC).isoformat(),
    }
    with TemporaryDirectory(dir=out, prefix=".staging-") as temp:
        stage = Path(temp)
        for layer, tile, vertices, indices in meshes:
            name = f"osm_{generation}_{tile[0]}_{tile[1]}_{layer}.bin"
            write_mesh(stage / name, vertices, indices)
            manifest["meshes"].append(
                {
                    "tile": tile,
                    "layer": layer,
                    "file": name,
                    "vertices": len(vertices),
                    "indices": len(indices),
                    "sha256": sha256(stage / name),
                }
            )
        (stage / "osm.json").write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8"
        )
        for entry in manifest["meshes"]:
            (stage / entry["file"]).replace(out / entry["file"])
        (stage / "osm.json").replace(out / "osm.json")
    current = {e["file"] for e in manifest["meshes"]}
    for stale in out.glob("osm_*.bin"):
        if stale.name not in current:
            stale.unlink()
    log.info("Eksport OSM %s: %d siatek, generacja %s", out, len(meshes), generation)
    return manifest


def main():
    """Uruchamia CLI export osm."""
    from krakbus.ingest.osm import ensure_pbf, load_snapshot

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--refresh", action="store_true", help="pobierz PBF ponownie i odbuduj snapshot"
    )
    args = parser.parse_args()
    setup_logging()
    config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    settings, bbox = config["unity_osm"], config["unity_terrain"]["bbox"]
    try:
        pbf = Path(settings["pbf_path"])
        meta = ensure_pbf(
            settings["pbf_url"],
            pbf,
            expected_sha256=settings.get("pbf_sha256"),
            refresh=args.refresh,
        )
        features, snapshot = load_snapshot(
            meta | {"path": str(pbf)}, bbox, Path(settings["snapshot_dir"])
        )
        export_osm(
            features,
            args.out or Path(settings["output_dir"]),
            terrain_manifest=Path(settings["terrain_manifest"]),
            bbox_2180=bbox,
            snapshot=snapshot,
            tile_size_m=settings["tile_size_m"],
            widths=settings["widths_m"],
            lane_width_m=settings["lane_width_m"],
            casing_m=settings["casing_m"],
        )
    except (ValueError, OSError, ImportError) as exc:
        parser.exit(1, f"export-osm: {exc}\n")


if __name__ == "__main__":
    main()
