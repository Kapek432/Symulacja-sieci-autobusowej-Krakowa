import pytest
from shapely.geometry import box, mapping, shape

from krakbus.viz.city.boundary import choose_boundary, plan_city


def test_boundary_requires_unambiguous_city_relation():
    good = {
        "id": 1,
        "tags": {"name": "Kraków", "boundary": "administrative", "admin_level": "8"},
        "geometry": mapping(box(19.9, 50, 20, 50.1)),
    }
    assert choose_boundary([good])["id"] == 1
    for values in [[], [good, good | {"id": 2}]]:
        with pytest.raises(ValueError, match="jednoznacz"):
            choose_boundary(values)


def test_plan_covers_city_and_shared_edges():
    boundary = {"id": 1, "geometry": mapping(box(-120, -60, 1100, 800)), "local": True}
    p = plan_city(boundary, {"tile_size_m": 1000, "source_margin_m": 16})
    assert {(t["ix"], t["iz"]) for t in p["tiles"]} == {
        (-1, -1),
        (0, -1),
        (1, -1),
        (-1, 0),
        (0, 0),
        (1, 0),
    }
    assert p["local_rect"] == [-1000, -1000, 2000, 1000]
    assert p["tiles"][0]["rect"][2] == p["tiles"][1]["rect"][0] == 0
    assert box(*p["local_rect"]).covers(shape(boundary["geometry"]))
    for t in p["tiles"]:
        assert t["source_bbox"][0] < t["source_bbox"][2]


def test_negative_indices_and_projection_margin():
    b = {"id": 1, "local": True, "geometry": mapping(box(-999, -999, -1, -1))}
    p = plan_city(b, {"tile_size_m": 1000, "source_margin_m": 16})
    assert p["tiles"][0]["id"] == "-1_-1"
    assert len(p["tiles"]) == 1
    x0, y0, x1, y1 = p["tiles"][0]["source_bbox"]
    assert x1 - x0 > 1000 and y1 - y0 > 1000
