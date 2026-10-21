import json

import numpy as np
import pytest
import rasterio
from rasterio.transform import from_bounds

from krakbus.viz.city.rasters import export_raster_tile
from krakbus.viz.export_terrain import LOCAL_CRS


def sources(tmp_path, hole=False):
    root = tmp_path / "source"
    root.mkdir()
    for layer, data in [
        ("nmt", np.tile(np.arange(204, dtype="float32"), (104, 1))[None] + 200),
        ("ortho", np.full((3, 104, 204), 128, dtype="uint8")),
    ]:
        path = root / f"{layer}_0.tif"
        with rasterio.open(
            path,
            "w",
            driver="GTiff",
            width=204,
            height=104,
            count=data.shape[0],
            dtype=data.dtype,
            crs=LOCAL_CRS,
            transform=from_bounds(-2, -2, 202, 102, 204, 104),
        ) as ds:
            ds.write(data)
            mask = np.full((104, 204), 255, dtype="uint8")
            if hole:
                mask[45:47, 45:47] = 0
            ds.write_mask(mask)
    return {"nmt": [str(root / "nmt_0.tif")], "ortho": [str(root / "ortho_0.tif")]}


SETTINGS = {
    "levels": [
        {"grid_size": 33, "texture_size": 64},
        {"grid_size": 17, "texture_size": 32},
    ],
    "height_origin_m": 200,
}


def test_adjacent_tiles_share_heights_and_north_texture(tmp_path):
    src = sources(tmp_path)
    left = export_raster_tile(
        {"id": "0_0", "rect": [0, 0, 100, 100]}, src, SETTINGS, tmp_path / "out"
    )
    right = export_raster_tile(
        {"id": "1_0", "rect": [100, 0, 200, 100]}, src, SETTINGS, tmp_path / "out"
    )

    def height(level):
        return np.fromfile(tmp_path / "out" / level["heights"], dtype="<f4").reshape(
            33, 33
        )

    np.testing.assert_array_equal(
        height(left["levels"][0])[:, -1], height(right["levels"][0])[:, 0]
    )
    assert height(left["levels"][0])[16, 0] < height(left["levels"][0])[16, -1]
    assert left["levels"][0]["valid_fraction"] == 1


def test_nested_lods_preserve_nodata(tmp_path):
    m = export_raster_tile(
        {"id": "0_0", "rect": [0, 0, 100, 100]},
        sources(tmp_path, True),
        SETTINGS,
        tmp_path / "out",
    )
    fine, coarse = m["levels"]
    h = np.fromfile(tmp_path / "out" / fine["heights"], "<f4").reshape(33, 33)
    c = np.fromfile(tmp_path / "out" / coarse["heights"], "<f4").reshape(17, 17)
    np.testing.assert_array_equal(h[::2, ::2], c)
    assert np.fromfile(tmp_path / "out" / coarse["mask"], "uint8").min() == 0


def test_resume_and_changed_sources(tmp_path):
    src = sources(tmp_path)
    tile = {"id": "0_0", "rect": [0, 0, 100, 100]}
    out = tmp_path / "out"
    m = export_raster_tile(tile, src, SETTINGS, out)
    first = out / m["levels"][0]["heights"]
    stamp = first.stat().st_mtime_ns
    assert export_raster_tile(tile, src, SETTINGS, out) == m
    assert first.stat().st_mtime_ns == stamp
    # A complete cache is content checked, not merely recognized by filename.
    first.write_bytes(b"broken")
    export_raster_tile(tile, src, SETTINGS, out)
    assert first.stat().st_size == 33 * 33 * 4
    assert json.loads((out / "0_0/raster.json").read_text())["levels"][0]["files"]
    before = np.fromfile(first, "<f4")[33 * 16 + 16]
    with rasterio.open(src["nmt"][0], "r+") as ds:
        ds.write(ds.read() + 10)
    changed = export_raster_tile(tile, src, SETTINGS, out)
    assert changed["identity"] != m["identity"]
    assert np.fromfile(out / changed["levels"][0]["heights"], "<f4")[
        33 * 16 + 16
    ] == pytest.approx(before + 10)


def test_source_windows_are_bounded(tmp_path):
    huge = tmp_path / "huge.tif"
    with rasterio.open(
        huge,
        "w",
        driver="GTiff",
        width=5000,
        height=5000,
        count=1,
        dtype="float32",
        crs=LOCAL_CRS,
        transform=from_bounds(0, 0, 5000, 5000, 5000, 5000),
        tiled=True,
        SPARSE_OK=True,
    ):
        pass
    with pytest.raises(ValueError, match="16 mln"):
        export_raster_tile(
            {"id": "0_0", "rect": [0, 0, 100, 100]},
            {"nmt": [str(huge)], "ortho": [str(huge)]},
            SETTINGS,
            tmp_path / "out",
        )
