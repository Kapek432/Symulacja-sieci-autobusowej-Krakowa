"""Warstwy mapy OSM: szerokosci, pomijane obiekty, otwory i uklad lokalny."""

import pytest

shapely = pytest.importorskip("shapely", reason="uv run --group geodata pytest")

from krakbus.ingest.osm import Feature
from krakbus.viz import osm_layers as ol
from krakbus.viz.geo import to_xz

WIDTHS = {
    "primary": 14,
    "residential": 6,
    "service": 4,
    "footway": 2.2,
    "pedestrian": 4,
}
LON, LAT = 19.9250, 50.0600


def square(lon, lat, d):
    return [(lon, lat), (lon + d, lat), (lon + d, lat + d), (lon, lat + d), (lon, lat)]


def local_point(lat, lon):
    x, z = to_xz(lat, lon)
    return shapely.Point(float(x), float(z))


def layers(features):
    return ol.build_layers(features, widths=WIDTHS, lane_width_m=3, casing_m=0.75)


def test_width_priority():
    w = dict(WIDTHS)
    assert (
        ol.road_width(
            {"highway": "residential", "width": "7"}, widths=w, lane_width_m=3
        )
        == 7
    )
    assert (
        ol.road_width(
            {"highway": "residential", "lanes": "3"}, widths=w, lane_width_m=3
        )
        == 9
    )
    assert ol.road_width({"highway": "residential"}, widths=w, lane_width_m=3) == 6


def test_width_parsing_variants():
    values = ("3,5", "5 m", "5m", "ok. 6", None)
    assert [ol.parse_width(v) for v in values] == [3.5, 5, 5, None, None]


def test_skipped_highways():
    for tags in (
        {"highway": "construction"},
        {"highway": "primary", "tunnel": "yes"},
        {"highway": "primary", "layer": "-1"},
        {"highway": "motorway_junction"},
    ):
        assert ol.road_width(tags, widths=WIDTHS, lane_width_m=3) is None


def test_tunnel_no_is_drawn():
    tags = {"highway": "primary", "tunnel": "no", "layer": "1"}
    assert ol.road_width(tags, widths=WIDTHS, lane_width_m=3) == 14


def test_casing_wider_than_road_and_local_coords():
    line = shapely.LineString([(LON, LAT), (LON + 0.001, LAT)])
    result = layers([Feature("w1", {"highway": "residential"}, line)])
    assert set(result) == set(ol.LAYERS)
    assert result["road_casing"].area > result["road"].area
    assert result["road"].contains(local_point(LAT, LON + 0.0005))
    assert result["road"].area == pytest.approx(6 * 71.5, rel=0.02)


def test_footway_class_goes_to_footway_layer():
    line = shapely.LineString([(LON, LAT), (LON + 0.001, LAT)])
    result = layers([Feature("w1", {"highway": "footway"}, line)])
    assert result["road"].is_empty and not result["footway"].is_empty


def test_pedestrian_area_is_polygon_in_footway():
    area = shapely.Polygon(square(LON, LAT, 0.001))
    result = layers([Feature("a2", {"highway": "pedestrian", "area": "yes"}, area)])
    assert result["footway"].contains(local_point(LAT + 0.0005, LON + 0.0005))
    assert result["road"].is_empty


def test_green_and_water_tags():
    poly = shapely.Polygon(square(LON, LAT, 0.001))
    cases = [
        ({"leisure": "park"}, "green"),
        ({"landuse": "grass"}, "green"),
        ({"natural": "wood"}, "green"),
        ({"natural": "water"}, "water"),
        ({"waterway": "riverbank"}, "water"),
        ({"water": "pond"}, "water"),
    ]
    for tags, layer in cases:
        result = layers([Feature("a1", tags, poly)])
        assert not result[layer].is_empty, tags
    assert all(
        g.is_empty
        for g in layers([Feature("a1", {"landuse": "residential"}, poly)]).values()
    )


def test_multipolygon_hole_survives():
    lake = shapely.Polygon(
        square(LON, LAT, 0.002), [square(LON + 0.0007, LAT + 0.0007, 0.0006)]
    )
    result = layers([Feature("a3", {"natural": "water"}, lake)])
    assert not result["water"].contains(local_point(LAT + 0.001, LON + 0.001))
    assert result["water"].contains(local_point(LAT + 0.0003, LON + 0.0003))


def test_invalid_polygon_is_repaired():
    bow_tie = shapely.Polygon(
        [
            (LON, LAT),
            (LON + 0.001, LAT + 0.001),
            (LON + 0.001, LAT),
            (LON, LAT + 0.001),
            (LON, LAT),
        ]
    )
    assert not bow_tie.is_valid
    result = layers([Feature("a4", {"leisure": "park"}, bow_tie)])
    assert not result["green"].is_empty and result["green"].is_valid
