import json

import numpy as np
import pytest
import shapely
from shapely.geometry import LineString, Polygon

from krakbus.ingest.osm import Feature
from krakbus.viz.city.layers import FeatureIndex, export_osm_tile
from krakbus.viz.geo import EARTH_R, ORIGIN_LAT, ORIGIN_LON


def geo(g):
    return shapely.transform(
        g,
        lambda c: np.column_stack(
            (
                c[:, 0] / EARTH_R / np.cos(np.radians(ORIGIN_LAT)) * 180 / np.pi
                + ORIGIN_LON,
                c[:, 1] / EARTH_R * 180 / np.pi + ORIGIN_LAT,
            )
        ),
    )


def test_spatial_layers_clip_water_holes_and_bind_terrain(tmp_path):
    water = Polygon(
        [(0, 0), (100, 0), (100, 100), (0, 100)],
        [[(30, 30), (70, 30), (70, 70), (30, 70)]],
    )
    features = [
        Feature("a1", {"natural": "water"}, geo(water)),
        Feature("w2", {"highway": "primary"}, geo(LineString([(-10, 20), (110, 20)]))),
        Feature(
            "w3", {"highway": "primary"}, geo(LineString([(1000, 20), (1100, 20)]))
        ),
    ]
    index = FeatureIndex(features)
    assert len(index.query([0, 0, 100, 100], margin=20)) == 2
    tile = {"id": "0_0", "rect": [0, 0, 100, 100]}
    settings = {
        "levels": [{"grid_size": 33, "texture_size": 64}],
        "osm_settings": {
            "widths_m": {"primary": 10},
            "lane_width_m": 3,
            "casing_m": 0.75,
        },
    }
    terrain = {
        "levels": [
            {
                "heights": "h.f32",
                "mask": "m.mask",
                "files": {"h.f32": {"sha256": "a" * 64}},
            }
        ]
    }
    m = export_osm_tile(tile, index.query(tile["rect"]), terrain, settings, tmp_path)
    meta = json.loads((tmp_path / m[0]["osm"]).read_text())
    assert meta["terrain_identity"] == "a" * 64
    assert {e["layer"] for e in meta["meshes"]} == {"water", "road", "road_casing"}
    for e in meta["meshes"]:
        b = np.fromfile(tmp_path / e["file"], dtype="uint8")
        assert b.size == 8 + e["vertices"] * 8 + e["indices"] * 4
        if e["layer"] == "water":
            points = np.frombuffer(b[8 : 8 + e["vertices"] * 8], dtype="<f4").reshape(
                -1, 2
            )
            indices = np.frombuffer(b[8 + e["vertices"] * 8 :], dtype="<i4").reshape(
                -1, 3
            )
            triangles = points[indices]
            first = triangles[:, 1] - triangles[:, 0]
            second = triangles[:, 2] - triangles[:, 0]
            area = (
                np.abs(first[:, 0] * second[:, 1] - first[:, 1] * second[:, 0]).sum()
                / 2
            )
            assert area == pytest.approx(8400, abs=0.1)
