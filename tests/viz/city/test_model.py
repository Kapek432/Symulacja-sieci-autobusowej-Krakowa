import copy

import pytest

from krakbus.viz.city.model import validate_city_manifest


def manifest():
    return {
        "schema_version": 1,
        "origin": {"lat": 50.0617, "lon": 19.9373},
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": 200.0,
        "local_rect": [0, 0, 1000, 1000],
        "tile_size_m": 1000,
        "levels": [
            {"grid_size": n, "texture_size": t}
            for n, t in [(257, 1024), (129, 512), (65, 256), (33, 128)]
        ],
        "tiles": [
            {
                "id": "0_0",
                "ix": 0,
                "iz": 0,
                "rect": [0, 0, 1000, 1000],
                "levels": [
                    {
                        "heights": "0_0/h.f32",
                        "mask": "0_0/h.mask",
                        "texture": "0_0/t.png",
                        "osm": "0_0/osm.json",
                        "files": {
                            name: {"sha256": "a" * 64, "bytes": 4}
                            for name in [
                                "0_0/h.f32",
                                "0_0/h.mask",
                                "0_0/t.png",
                                "0_0/osm.json",
                            ]
                        },
                    }
                    for _ in range(4)
                ],
            }
        ],
    }


def test_nested_levels_and_safe_relative_paths():
    m = manifest()
    assert validate_city_manifest(m)["tiles"][0]["id"] == "0_0"
    for path in ["../x", "/x", "C:/x", "a/../../x", "a\\x"]:
        bad = copy.deepcopy(m)
        bad["tiles"][0]["levels"][0]["texture"] = path
        with pytest.raises(ValueError):
            validate_city_manifest(bad)


@pytest.mark.parametrize("change", ["nan", "hash", "duplicate", "bounds", "levels"])
def test_invalid_contract_is_rejected(change):
    m = manifest()
    if change == "nan":
        m["height_origin_m"] = float("nan")
    elif change == "hash":
        m["tiles"][0]["levels"][0]["files"]["0_0/t.png"]["sha256"] = ""
    elif change == "duplicate":
        m["tiles"].append(copy.deepcopy(m["tiles"][0]))
    elif change == "bounds":
        m["tiles"][0]["rect"][2] = 999
    else:
        m["levels"][1]["grid_size"] = 127
    with pytest.raises(ValueError):
        validate_city_manifest(m)
