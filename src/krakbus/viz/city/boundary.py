"""Administrative boundary and one integer tile lattice in replay coordinates."""

import json
import math
from pathlib import Path

import numpy as np
import shapely
from rasterio.warp import transform, transform_bounds
from shapely.geometry import mapping, shape

from krakbus.viz.export_terrain import LOCAL_CRS, sha256


def choose_boundary(candidates: list[dict]) -> dict:
    """Wybiera jednoznaczną granicę administracyjną Krakowa.

    Args:
        candidates: Kandydaci z tags i geometrią GeoJSON.

    Returns:
        Wybrany rekord granicy.

    Raises:
        ValueError: Brak jednej poprawnej, niepustej granicy poziomu 8 dla Krakowa.
    """
    matches = [
        c
        for c in candidates
        if c["tags"].get("name") == "Kraków"
        and c["tags"].get("boundary") == "administrative"
        and c["tags"].get("admin_level") == "8"
    ]
    if (
        len(matches) != 1
        or not shape(matches[0]["geometry"]).is_valid
        or shape(matches[0]["geometry"]).is_empty
    ):
        raise ValueError(
            "Brak jednoznacznej poprawnej granicy administracyjnej Krakowa"
        )
    return matches[0]


def read_city_boundary(pbf: Path) -> dict:
    """Odczytuje relację granicy Krakowa z lokalnego PBF.

    Args:
        pbf: Ścieżka snapshotu OpenStreetMap.

    Returns:
        Rekord granicy z geometrią, identyfikatorem i SHA źródła.
    """
    import osmium

    factory = osmium.geom.WKBFactory()
    candidates = []
    for obj in (
        osmium.FileProcessor(str(pbf))
        .with_locations()
        .with_areas()
        .with_filter(osmium.filter.KeyFilter("boundary"))
    ):
        if not obj.is_area() or obj.from_way():
            continue
        tags = dict(obj.tags)
        if tags.get("name") != "Kraków" or tags.get("admin_level") != "8":
            continue
        wkb = factory.create_multipolygon(obj)
        geom = shapely.from_wkb(bytes.fromhex(wkb) if isinstance(wkb, str) else wkb)
        candidates.append(
            {"id": int(obj.orig_id()), "tags": tags, "geometry": mapping(geom)}
        )
    return choose_boundary(candidates) | {
        "pbf_sha256": sha256(pbf),
        "pbf_file": Path(pbf).name,
    }


def plan_city(boundary: dict, settings: dict) -> dict:
    """Wyznacza wspólną całkowitą siatkę kafelków miasta.

    Floor i ceil względem jednego origin zapewniają wspólne krawędzie również dla
    ujemnych indeksów. Do planu trafiają kafelki przecinające granicę, a nie cały
    prostokąt obwiedni.

    Args:
        boundary: Rekord granicy GeoJSON; local wskazuje lokalne współrzędne.
        settings: Ustawienia tile_size_m i source_margin_m.

    Returns:
        Plan kafelków z lokalnymi granicami i bbox źródeł EPSG:2180.
    """
    geom = shape(boundary["geometry"])
    if not boundary.get("local"):

        def project(coords):
            a, b = transform(
                "EPSG:4326", LOCAL_CRS, coords[:, 0].tolist(), coords[:, 1].tolist()
            )
            return np.column_stack([a, b])

        geom = shapely.transform(geom, project)
    size = settings["tile_size_m"]
    x0, z0, x1, z1 = geom.bounds
    imin, jmin = math.floor(x0 / size), math.floor(z0 / size)
    imax, jmax = math.ceil(x1 / size), math.ceil(z1 / size)
    tiles = []
    for j in range(jmin, jmax):
        for i in range(imin, imax):
            rect = [i * size, j * size, (i + 1) * size, (j + 1) * size]
            if not geom.intersects(shapely.box(*rect)):
                continue
            bbox = np.array(
                transform_bounds(LOCAL_CRS, "EPSG:2180", *rect, densify_pts=21)
            )
            margin = settings["source_margin_m"]
            bbox += [-margin, -margin, margin, margin]
            tiles.append(
                {
                    "id": f"{i}_{j}",
                    "ix": i,
                    "iz": j,
                    "rect": rect,
                    "source_bbox": bbox.tolist(),
                    "city_intersects": bool(geom.intersects(shapely.box(*rect))),
                }
            )
    rect = [imin * size, jmin * size, imax * size, jmax * size]
    return {
        "boundary": boundary,
        "boundary_local": json.loads(shapely.to_geojson(geom)),
        "local_rect": rect,
        "tiles": tiles,
        "tile_size_m": size,
        "source_bbox": list(
            transform_bounds(LOCAL_CRS, "EPSG:2180", *rect, densify_pts=21)
        ),
    }
