import json
import shutil

import numpy as np
import pytest

from krakbus.viz.city import corridor
from krakbus.viz.city.rasters import file_info


@pytest.fixture
def bundle(tmp_path):
    source = tmp_path / "city"
    root = source / "generations/source"
    root.mkdir(parents=True)
    tiles = []
    for x in range(3):
        for z in range(2):
            name = f"{x}_{z}"
            (root / name).mkdir()
            heights, mask = f"{name}/h.f32", f"{name}/h.mask"
            np.zeros(9, dtype="float32").tofile(root / heights)
            np.ones(9, dtype="uint8").tofile(root / mask)
            tiles.append(
                {
                    "id": name,
                    "ix": x,
                    "iz": z,
                    "rect": [100 * x, 100 * z, 100 * (x + 1), 100 * (z + 1)],
                    "levels": [
                        {
                            "heights": heights,
                            "mask": mask,
                            "texture": heights,
                            "osm": heights,
                            "files": {p: file_info(root / p) for p in (heights, mask)},
                        }
                    ],
                }
            )
    origin = {"lat": 50.0617, "lon": 19.9373}
    manifest = {
        "schema_version": 1,
        "vertical_datum": "PL-EVRF2007-NH",
        "origin": origin,
        "height_origin_m": 200,
        "tile_size_m": 100,
        "local_rect": [0, 0, 300, 200],
        "tiles": tiles,
        "levels": [{"grid_size": 3, "texture_size": 16}],
        "generation": "generations/source",
        "complete": True,
    }
    (root / "bridges.json").write_text('{"profiles":[]}')
    manifest["bridges_file"] = "bridges.json"
    manifest["extra_files"] = {"bridges.json": file_info(root / "bridges.json")}
    (source / "city.json").write_text(json.dumps(manifest))
    network = tmp_path / "network.json"
    network.write_text(
        json.dumps(
            {
                "meta": {"origin": origin},
                "segments": [
                    {"routes": ["179"], "points": [10, 50, 190, 50]},
                    {"routes": ["999"], "points": [210, 150, 290, 150]},
                ],
            }
        )
    )
    return source, network, tmp_path / "corridor"


def test_selects_buffered_route_without_unrelated_tiles_and_is_standalone(bundle):
    source, network, out = bundle
    original = (source / "city.json").read_bytes()
    result = corridor.export_corridor(source, network, out, "179", 5)
    assert [t["id"] for t in result["tiles"]] == ["0_0", "1_0"]
    assert result["local_rect"] == [0, 0, 200, 100]
    assert result["corridor"]["route"] == "179"
    assert result["corridor"]["coverage"]["complete"]
    assert (source / "city.json").read_bytes() == original
    root = out / result["generation"]
    assert not (root / "2_1").exists()
    assert (root / "0_0/h.mask").read_bytes() == b"\x01" * 9
    assert not (root / "0_0/h.mask").is_symlink()
    assert (root / "bridges.json").read_text() == '{"profiles":[]}'
    shutil.rmtree(source)
    assert corridor.check_coverage(result, root)["complete"]


@pytest.mark.parametrize(
    "failure", ["coverage", "corrupt", "origin", "route", "margin", "nodata"]
)
def test_rejects_invalid_input_without_replacing_previous_output(bundle, failure):
    source, network, out = bundle
    out.mkdir()
    (out / "city.json").write_text("previous")
    route, margin = "179", 5
    if failure == "coverage":
        margin = 1000
    elif failure == "corrupt":
        (source / "generations/source/0_0/h.mask").write_bytes(b"bad")
    elif failure == "origin":
        n = json.loads(network.read_text())
        n["meta"]["origin"]["lat"] += 1
        network.write_text(json.dumps(n))
    elif failure == "route":
        route = "missing"
    elif failure == "margin":
        margin = float("nan")
    else:
        mask = source / "generations/source/0_0/h.mask"
        np.zeros(9, dtype="uint8").tofile(mask)
        manifest = json.loads((source / "city.json").read_text())
        manifest["tiles"][0]["levels"][0]["files"]["0_0/h.mask"] = file_info(mask)
        (source / "city.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError):
        corridor.export_corridor(source, network, out, route, margin)
    assert (out / "city.json").read_text() == "previous"


def test_cli_exports_requested_route(bundle, monkeypatch):
    source, network, out = bundle
    monkeypatch.setattr(
        "sys.argv",
        [
            "export-city-corridor",
            "--city",
            str(source),
            "--network",
            str(network),
            "--out",
            str(out),
            "--route",
            "179",
            "--margin-m",
            "5",
        ],
    )
    corridor.main()
    assert len(json.loads((out / "city.json").read_text())["tiles"]) == 2
