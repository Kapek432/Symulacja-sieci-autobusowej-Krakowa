import json

from shapely.geometry import LineString
from test_layers import geo

from krakbus.ingest.osm import Feature
from krakbus.viz.city.bridges import export_bridge_profiles, make_height_sampler


def test_bridge_interpolates_verified_abutments(tmp_path):
    net = {
        "segments": [
            {
                "from_stop": "a",
                "to_stop": "b",
                "routes": ["179"],
                "points": [[0, 0], [50, 0], [100, 0]],
            }
        ]
    }
    features = [
        Feature(
            "w1",
            {"highway": "primary", "bridge": "yes", "layer": "1"},
            geo(LineString([(25, 0), (75, 0)])),
        )
    ]

    def height(x, z):
        return 220 if x < 25 else 230 if x > 75 else 190

    m = export_bridge_profiles(net, features, height, tmp_path / "bridges.json")
    assert m["profiles"][0]["segment_id"] == "a>b"
    assert m["profiles"][0]["points"][0][2] == 220
    assert m["profiles"][0]["points"][-1][2] == 230
    assert m["profiles"][0]["routes"] == ["179"]
    assert json.loads((tmp_path / "bridges.json").read_text())["approximation"]


def test_ambiguous_bridge_is_reported(tmp_path):
    net = {
        "segments": [
            {
                "from_stop": "a",
                "to_stop": "b",
                "routes": ["179"],
                "points": [[0, 0], [100, 0]],
            }
        ]
    }
    features = [
        Feature(
            "w1",
            {"highway": "primary", "bridge": "yes"},
            geo(LineString([(25, 0), (75, 0)])),
        )
    ]
    m = export_bridge_profiles(
        net, features, lambda x, z: None, tmp_path / "bridges.json"
    )
    assert not m["profiles"]
    assert m["unresolved"]


def test_height_sampler_uses_triangle_and_preserves_missing(tmp_path):
    import numpy as np

    h = np.array([220, 220, 220, 220, 260, 220, 220, 220, 220], dtype="<f4")
    mask = np.ones(9, dtype="uint8")
    h.tofile(tmp_path / "h")
    mask.tofile(tmp_path / "m")
    manifest = {
        "tile_size_m": 1000,
        "levels": [{"grid_size": 3}],
        "tiles": [
            {
                "id": "0_0",
                "rect": [0, 0, 1000, 1000],
                "levels": [{"heights": "h", "mask": "m"}],
            }
        ],
    }
    sampler = make_height_sampler(manifest, tmp_path)
    assert sampler(250, 250) == 240
    assert sampler(2000, 250) is None
