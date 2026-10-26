"""Warstwy mapy z obiektow OSM, w metrach ukladu replayu (x na wschod, z na polnoc).

Szerokosc jezdni: tag width -> lanes x szerokosc pasa -> umowna tabela klas.
Brak danych o szerokosci jest typowy, wiec tabela jest jawnym przyblizeniem.
"""

import logging
import re

import numpy as np

from krakbus.viz.geo import to_xz

log = logging.getLogger(__name__)
LAYERS = ("green", "water", "footway", "road_casing", "road")
ROAD_CLASSES = {
    "primary",
    "primary_link",
    "secondary",
    "secondary_link",
    "tertiary",
    "tertiary_link",
    "residential",
    "unclassified",
    "living_street",
    "service",
}
FOOT_CLASSES = {"footway", "cycleway", "path", "steps", "pedestrian", "platform"}
GREEN = {
    "leisure": {"park", "garden", "pitch"},
    "landuse": {"grass", "forest", "meadow", "recreation_ground", "allotments"},
    "natural": {"wood", "scrub", "grassland"},
}
_WIDTH = re.compile(r"^\s*(\d+(?:[.,]\d+)?)\s*m?\s*$")


def parse_width(value: str | None) -> float | None:
    """Odczytuje szerokość z tagu OSM.

    Args:
        value: Tekst tagu width albo None.

    Returns:
        Szerokość w metrach albo None dla nierozpoznanej wartości.
    """
    if value is None:
        return None
    match = _WIDTH.match(value)
    return float(match.group(1).replace(",", ".")) if match else None


def _below_ground(tags: dict[str, str]) -> bool:
    if tags.get("tunnel", "no") != "no":
        return True
    try:
        return int(tags.get("layer", "0")) < 0
    except ValueError:
        return False


def road_width(
    tags: dict[str, str], *, widths: dict[str, float], lane_width_m: float
) -> float | None:
    """Dobiera szerokość rysowanej drogi z tagów i ustawień.

    Args:
        tags: Tagi obiektu OSM.
        widths: Domyślne szerokości klas dróg w metrach.
        lane_width_m: Szerokość jednego pasa w metrach.

    Returns:
        Szerokość w metrach albo None dla niewyświetlanego obiektu.
    """
    highway = tags.get("highway")
    if highway not in ROAD_CLASSES | FOOT_CLASSES or highway not in widths:
        return None
    if _below_ground(tags):
        return None
    width = parse_width(tags.get("width"))
    if width:
        return width
    lanes = tags.get("lanes", "")
    if lanes.isdigit() and int(lanes) > 0:
        return int(lanes) * lane_width_m
    return float(widths[highway])


def _to_local(geom):
    import shapely

    return shapely.transform(geom, lambda c: np.column_stack(to_xz(c[:, 1], c[:, 0])))


def _polygonal(geom):
    """Naprawione czesci powierzchniowe; None, gdy nic nie zostalo."""
    import shapely

    if not geom.is_valid:
        geom = shapely.make_valid(geom)
    # make_valid moze zwrocic kolekcje z MultiPolygon w srodku: rozpakuj dwa poziomy.
    parts = [
        p
        for g in shapely.get_parts(geom)
        for p in shapely.get_parts(g)
        if p.geom_type == "Polygon" and not p.is_empty
    ]
    return shapely.multipolygons(parts) if parts else None


def _area_layer(tags: dict[str, str]) -> str | None:
    if (
        tags.get("natural") == "water"
        or tags.get("waterway") == "riverbank"
        or "water" in tags
    ):
        return "water"
    if any(tags.get(k) in v for k, v in GREEN.items()):
        return "green"
    return None


def build_layers(
    features, *, widths: dict[str, float], lane_width_m: float, casing_m: float
) -> dict:
    """Buduje scalone geometrie warstw mapy w układzie replayu.

    Args:
        features: Obiekty OSM z tagami i geometrią geograficzną.
        widths: Szerokości domyślne klas dróg w metrach.
        lane_width_m: Domyślna szerokość pasa w metrach.
        casing_m: Poszerzenie obwódki drogi w metrach.

    Returns:
        Słownik LAYERS -> geometria lokalna po scaleniu union_all.
    """
    import shapely

    parts = {name: [] for name in LAYERS}
    skipped = 0
    for feature in features:
        tags, geom = feature.tags, _to_local(feature.geometry)
        is_area = geom.geom_type in ("Polygon", "MultiPolygon")
        if "highway" in tags:
            width = road_width(tags, widths=widths, lane_width_m=lane_width_m)
            if width is None:
                continue
            layer = "footway" if tags["highway"] in FOOT_CLASSES else "road"
            if is_area:
                shape = _polygonal(geom)
                if shape is None:
                    skipped += 1
                    continue
                parts[layer].append(shape)
                if layer == "road":
                    parts["road_casing"].append(
                        shape.buffer(casing_m, join_style="round")
                    )
                continue
            style = {"cap_style": "flat", "join_style": "round"}
            parts[layer].append(geom.buffer(width / 2, **style))
            if layer == "road":
                parts["road_casing"].append(geom.buffer(width / 2 + casing_m, **style))
        elif is_area and (layer := _area_layer(tags)):
            shape = _polygonal(geom)
            if shape is None:
                skipped += 1
                continue
            parts[layer].append(shape)
    if skipped:
        log.info("Pominieto %d obiektow OSM bez poprawnej powierzchni", skipped)
    return {
        name: shapely.union_all(items) if items else shapely.GeometryCollection()
        for name, items in parts.items()
    }
