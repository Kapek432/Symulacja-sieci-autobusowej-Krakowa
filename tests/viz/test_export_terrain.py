"""Terrain contract: real GeoTIFFs, known gradients, masks and replay coordinates."""

import json

import numpy as np
import pytest

rasterio = pytest.importorskip("rasterio", reason="uv run --group geodata pytest")
from rasterio.transform import from_bounds
from rasterio.warp import transform

from krakbus.viz import export_terrain as et
from krakbus.viz.geo import to_xz

BBOX = (566000, 244000, 566100, 244100)


def write_tif(path, values, *, bounds=BBOX, nodata=None, crs="EPSG:2180"):
    a = np.asarray(values)
    if a.ndim == 2:
        a = a[None]
    with rasterio.open(
        path,
        "w",
        driver="GTiff",
        width=a.shape[2],
        height=a.shape[1],
        count=a.shape[0],
        dtype=a.dtype,
        crs=crs,
        nodata=nodata,
        transform=from_bounds(*bounds, a.shape[2], a.shape[1]),
    ) as dst:
        dst.write(a)


def inputs(tmp_path, *, hole=False):
    src = tmp_path / "src"
    src.mkdir()
    h = np.full((100, 100), 220, dtype="float32")
    if hole:
        h[35:65, 35:65] = -9999
    write_tif(src / "nmt_0000.tif", h, nodata=-9999)
    rgb = np.zeros((3, 100, 100), dtype="uint8")
    rgb[0, :50] = 240  # north red
    rgb[2, 50:] = 240  # south blue
    write_tif(src / "ortho_0000.tif", rgb)
    return src


def export(src, out, **kwargs):
    return et.export_terrain(
        src,
        out,
        bbox=BBOX,
        grid_size=33,
        texture_size=64,
        height_origin_m=200,
        **kwargs,
    )


def test_local_projection_matches_existing_replay():
    lon, lat = transform(
        "EPSG:2180", "EPSG:4326", [566000, 567628.58], [244000, 244930.15]
    )
    x, z = transform(
        "EPSG:2180", et.LOCAL_CRS, [566000, 567628.58], [244000, 244930.15]
    )
    expected_x, expected_z = to_xz(lat, lon)
    np.testing.assert_allclose(x, expected_x, atol=0.001)
    np.testing.assert_allclose(z, expected_z, atol=0.001)


def test_export_absolute_heights_source_hashes_and_north_texture(tmp_path):
    out = tmp_path / "out"
    m = export(inputs(tmp_path), out)
    assert json.loads((out / "terrain.json").read_text(encoding="utf-8")) == m
    heights = np.fromfile(out / m["heights_file"], dtype="<f4").reshape(33, 33)
    mask = np.fromfile(out / m["valid_file"], dtype="uint8").reshape(33, 33)
    assert heights[16, 16] == pytest.approx(220)
    assert m["height_origin_m"] == 200
    assert mask[16, 16] == 1
    # A PNG intentionally has no GDAL georeference: it lives in terrain.json.
    with (
        pytest.warns(rasterio.errors.NotGeoreferencedWarning),
        rasterio.open(out / m["texture_file"]) as png,
    ):
        colors = png.read()
    assert colors[0, 8, 32] > 200
    assert colors[2, 55, 32] > 200
    assert len(m["sources"]) == 2
    assert all(len(s["sha256"]) == 64 for s in m["sources"])
    assert len(m["control_points"]) >= 3
    assert all(abs(p["roundtrip_error_m"]) < 0.01 for p in m["control_points"])


def test_height_rows_start_in_south_and_missing_pixels_stay_missing(tmp_path):
    src = inputs(tmp_path, hole=True)
    # South is 250, north is 210. A transpose or vertical flip breaks this.
    h = np.repeat(np.linspace(210, 250, 100, dtype="float32")[:, None], 100, axis=1)
    h[35:65, 35:65] = -9999
    write_tif(src / "nmt_0000.tif", h, nodata=-9999)
    out = tmp_path / "out"
    m = export(src, out)
    heights = np.fromfile(out / m["heights_file"], dtype="<f4").reshape(33, 33)
    mask = np.fromfile(out / m["valid_file"], dtype="uint8").reshape(33, 33)
    assert heights[4, 16] > heights[28, 16] + 25
    assert mask[16, 16] == 0
    assert np.isfinite(heights).all()
    assert 0 < m["valid_fraction"] < 1


def test_adjacent_tiles_do_not_introduce_a_seam(tmp_path):
    src = inputs(tmp_path)
    write_tif(
        src / "nmt_0000.tif",
        np.full((100, 50), 220, dtype="float32"),
        bounds=(566000, 244000, 566050, 244100),
    )
    write_tif(
        src / "nmt_0001.tif",
        np.full((100, 50), 220, dtype="float32"),
        bounds=(566050, 244000, 566100, 244100),
    )
    out = tmp_path / "out"
    m = export(src, out)
    a = np.fromfile(out / m["heights_file"], dtype="<f4").reshape(33, 33)
    assert a[16, 15:18] == pytest.approx([220, 220, 220])


@pytest.mark.parametrize("layer", ["nmt", "ortho"])
def test_a_missing_source_pixel_between_vertices_cuts_the_containing_cell(
    tmp_path, layer
):
    src = inputs(tmp_path)
    # A single 1 m gap falls between vertices of a roughly 3.2 m output grid.
    # A nearest-node coverage mask silently bridges this hole.
    with rasterio.open(src / f"{layer}_0000.tif", "r+") as ds:
        mask = np.full((100, 100), 255, dtype="uint8")
        mask[51, 51] = 0
        ds.write_mask(mask)
    out = tmp_path / "out"
    m = export(src, out)
    from rasterio.warp import transform

    x, z = transform("EPSG:2180", et.LOCAL_CRS, [566051.5], [244048.5])
    col = int((x[0] - m["x_min"]) / (m["x_max"] - m["x_min"]) * 32)
    row = int((z[0] - m["z_min"]) / (m["z_max"] - m["z_min"]) * 32)
    valid = np.fromfile(out / m["valid_file"], dtype="uint8").reshape(33, 33)
    assert not valid[row : row + 2, col : col + 2].all()


@pytest.mark.parametrize("grid", [1, 0, 4097])
def test_invalid_grid_is_rejected_before_output(tmp_path, grid):
    src = inputs(tmp_path)
    with pytest.raises(ValueError, match="grid"):
        et.export_terrain(
            src,
            tmp_path / "out",
            bbox=BBOX,
            grid_size=grid,
            texture_size=64,
            height_origin_m=200,
        )
    assert not (tmp_path / "out" / "terrain.json").exists()


def test_missing_layer_or_wrong_crs_has_actionable_error(tmp_path):
    src = inputs(tmp_path)
    write_tif(src / "nmt_0000.tif", np.ones((2, 2), dtype="float32"), crs="EPSG:4326")
    with pytest.raises(ValueError, match="2180"):
        export(src, tmp_path / "out")
    (src / "nmt_0000.tif").unlink()
    with pytest.raises(ValueError, match="nmt"):
        export(src, tmp_path / "out")


def test_empty_coverage_is_rejected(tmp_path):
    src = inputs(tmp_path)
    write_tif(
        src / "nmt_0000.tif", np.full((100, 100), -9999, dtype="float32"), nodata=-9999
    )
    with pytest.raises(ValueError, match="NMT"):
        export(src, tmp_path / "out")
