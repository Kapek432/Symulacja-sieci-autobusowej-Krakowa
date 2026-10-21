import json

import numpy as np
import pytest
from PIL import Image

from krakbus.viz.city.overview import bake_level
from krakbus.viz.city.rasters import file_info
from krakbus.viz.export_osm import write_mesh


def level_fixture(root):
    root.mkdir(exist_ok=True)
    pixels = np.zeros((32, 32, 4), dtype=np.uint8)
    pixels[:16] = [240, 20, 20, 255]
    pixels[16:] = [20, 20, 240, 255]
    pixels[0, 0, 3] = 0
    Image.fromarray(pixels).save(root / "photo.png")
    write_mesh(root / "green.bin", [[0, 70], [30, 70], [0, 100]], [0, 1, 2])
    osm = {
        "local_rect": [0, 0, 100, 100],
        "meshes": [
            {"layer": "green", "file": "green.bin", "vertices": 3, "indices": 3}
        ],
    }
    (root / "osm.json").write_text(json.dumps(osm))
    return {
        "texture": "photo.png",
        "osm": "osm.json",
        "files": {
            name: file_info(root / name)
            for name in ("photo.png", "osm.json", "green.bin")
        },
    }


def test_baked_map_keeps_north_palette_and_alpha(tmp_path):
    level = level_fixture(tmp_path)
    result = bake_level(tmp_path, level, 64)
    image = np.asarray(Image.open(tmp_path / result["map_texture"]))
    np.testing.assert_array_equal(image[10, 5, :3], [120, 185, 100])
    assert image[10, 50, 0] > image[10, 50, 2]
    assert image[50, 50, 2] > image[50, 50, 0]
    assert image[0, 0, 3] == 0
    assert result["map_texture_size"] == 64
    assert result["files"][result["map_texture"]] == file_info(
        tmp_path / result["map_texture"]
    )
    assert "map_texture" not in level  # source manifest stays unchanged


def test_baking_rejects_bad_source_hash_and_unsafe_mesh(tmp_path):
    level = level_fixture(tmp_path)
    (tmp_path / "green.bin").write_bytes(b"bad")
    with pytest.raises(ValueError, match="SHA|uszkodzony"):
        bake_level(tmp_path, level, 64)
    level = level_fixture(tmp_path)
    osm = json.loads((tmp_path / "osm.json").read_text())
    osm["meshes"][0]["file"] = "../outside.bin"
    (tmp_path / "osm.json").write_text(json.dumps(osm))
    level["files"]["osm.json"] = file_info(tmp_path / "osm.json")
    with pytest.raises(ValueError, match="sciezka"):
        bake_level(tmp_path, level, 64)


def test_upgrade_preserves_old_generation_on_success_and_failure(tmp_path, monkeypatch):
    from test_rasters import SETTINGS, sources

    from krakbus.viz.city import overview
    from krakbus.viz.city.bundle import check_coverage, publish_city
    from krakbus.viz.city.layers import export_osm_tile
    from krakbus.viz.city.rasters import export_raster_tile

    stage, destination = tmp_path / "stage", tmp_path / "dest"
    tile = {"id": "0_0", "ix": 0, "iz": 0, "rect": [0, 0, 100, 100]}
    settings = SETTINGS | {
        "osm_settings": {"widths_m": {}, "lane_width_m": 3, "casing_m": 0.75}
    }
    raster = export_raster_tile(tile, sources(tmp_path), settings, stage)
    for level, layers in zip(
        raster["levels"],
        export_osm_tile(tile, [], raster, settings, stage),
        strict=True,
    ):
        level["osm"] = layers["osm"]
        level["files"].update(layers["files"])
    manifest = {
        "schema_version": 1,
        "origin": {"lat": 50.0617, "lon": 19.9373},
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": 200,
        "tile_size_m": 100,
        "local_rect": [0, 0, 100, 100],
        "levels": SETTINGS["levels"],
        "tiles": [raster],
        "complete": True,
    }
    (stage / "city.json").write_text(json.dumps(manifest))
    old = publish_city(stage, destination)
    old_index = (destination / "city.json").read_bytes()
    old_files = {
        str(p.relative_to(destination)): p.read_bytes()
        for p in (destination / old["generation"]).rglob("*")
        if p.is_file()
    }
    bake = overview.bake_level

    def fail(*args):
        raise ValueError("interrupted")

    monkeypatch.setattr(overview, "bake_level", fail)
    with pytest.raises(ValueError, match="interrupted"):
        overview.bake_bundle(destination, size=32, minimum_lod=1)
    assert (destination / "city.json").read_bytes() == old_index
    monkeypatch.setattr(overview, "bake_level", bake)
    new = overview.bake_bundle(destination, size=32, minimum_lod=1)
    assert new["generation"] != old["generation"]
    assert "map_texture" in new["tiles"][0]["levels"][1]
    assert check_coverage(new, destination / new["generation"])["complete"]
    for name, payload in old_files.items():
        assert (destination / name).read_bytes() == payload


def test_rebake_repairs_partial_png_without_modifying_shared_inode(tmp_path):
    import os

    level = level_fixture(tmp_path)
    result = bake_level(tmp_path, level, 64)
    target = tmp_path / result["map_texture"]
    target.write_bytes(b"partial PNG")
    old_link = tmp_path / "published_old.png"
    os.link(target, old_link)
    repaired = bake_level(tmp_path, level, 64)
    assert old_link.read_bytes() == b"partial PNG"
    with Image.open(tmp_path / repaired["map_texture"]) as image:
        image.load()
        assert image.size == (64, 64)
