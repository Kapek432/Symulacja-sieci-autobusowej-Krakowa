"""NMT pod brylami: rzeczywisty obrys, kafelki i wszystkie wyswietlane LOD."""

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import shapely

from krakbus.viz.city.model import safe_path, validate_city_manifest
from krakbus.viz.export_osm import _load_terrain
from krakbus.viz.export_terrain import sha256


@dataclass
class GroundGrid:
    rect: tuple
    heights: np.ndarray
    valid: np.ndarray

    def minimum(self, polygon):
        poly = polygon.intersection(shapely.box(*self.rect))
        if poly.area <= 1e-9:
            return math.inf
        x0, z0, x1, z1 = self.rect
        n = len(self.heights)
        dx, dz = (x1 - x0) / (n - 1), (z1 - z0) / (n - 1)
        a, b, c, d = poly.bounds
        c0, c1 = max(0, math.floor((a - x0) / dx)), min(n - 1, math.ceil((c - x0) / dx))
        r0, r1 = max(0, math.floor((b - z0) / dz)), min(n - 1, math.ceil((d - z0) / dz))
        rows, cols = np.mgrid[r0:r1, c0:c1]
        cells = shapely.box(
            x0 + cols * dx, z0 + rows * dz, x0 + (cols + 1) * dx, z0 + (rows + 1) * dz
        )
        touched = shapely.intersects(poly, cells)
        rows, cols = rows[touched], cols[touched]
        nr = rows[:, None] + np.array([0, 0, 1, 1])
        nc = cols[:, None] + np.array([0, 1, 0, 1])
        if not self.valid[nr, nc].all():
            return None
        return float(self.heights[nr, nc].min())


@dataclass
class BuildingGround:
    rect: tuple
    height_origin: float
    digest: str
    kind: str
    grids: list[GroundGrid]
    area: object

    def minimum(self, polygon):
        minimum = math.inf
        for grid in self.grids:
            value = grid.minimum(polygon)
            if value is None:
                return None
            minimum = min(minimum, value)
        return minimum if math.isfinite(minimum) else None


def city_bbox(path: Path) -> list[float]:
    m = validate_city_manifest(json.loads(Path(path).read_text()))
    boxes = np.asarray([t["source_bbox"] for t in m["tiles"]], dtype=float)
    return [
        float(boxes[:, 0].min()),
        float(boxes[:, 1].min()),
        float(boxes[:, 2].max()),
        float(boxes[:, 3].max()),
    ]


def load_ground(terrain_manifest, bbox, city_manifest=None) -> BuildingGround:
    if city_manifest is None:
        path = Path(terrain_manifest)
        m = _load_terrain(path, bbox)
        n = m["grid_size"]
        rect = tuple(m[k] for k in ("x_min", "z_min", "x_max", "z_max"))
        heights = np.fromfile(path.parent / m["heights_file"], dtype="<f4").reshape(
            n, n
        )
        valid = np.fromfile(path.parent / m["valid_file"], dtype="uint8").reshape(n, n)
        return BuildingGround(
            rect,
            float(m["height_origin_m"]),
            sha256(path),
            "terrain",
            [GroundGrid(rect, heights, valid)],
            shapely.box(*rect),
        )
    path = Path(city_manifest)
    m = validate_city_manifest(json.loads(path.read_text()))
    root = (
        path.parent / safe_path(m["generation"]) if m.get("generation") else path.parent
    )
    grids = []
    for tile in m["tiles"]:
        for lod, level in enumerate(tile["levels"]):
            arrays = []
            for key, dtype in (("heights", "<f4"), ("mask", "uint8")):
                name = safe_path(level[key])
                file = root / name
                info = level["files"][name]
                if (
                    not file.is_file()
                    or file.stat().st_size != info["bytes"]
                    or sha256(file) != info["sha256"]
                ):
                    raise ValueError(f"Brak/uszkodzony plik NMT miasta: {name}")
                n = m["levels"][lod]["grid_size"]
                arrays.append(np.fromfile(file, dtype=dtype).reshape(n, n))
            heights, valid = arrays
            if (valid > 1).any() or not np.isfinite(heights[valid != 0]).all():
                raise ValueError(f"Niepoprawne NMT miasta: {tile['id']}")
            grids.append(GroundGrid(tuple(tile["rect"]), heights, valid))
    area = shapely.union_all([shapely.box(*t["rect"]) for t in m["tiles"]])
    return BuildingGround(
        tuple(m["local_rect"]),
        float(m["height_origin_m"]),
        sha256(path),
        "city",
        grids,
        area,
    )
