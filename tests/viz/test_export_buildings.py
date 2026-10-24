"""Paczka budynkow LoD1 dla Unity: bryly, podstawa wzgledem NMT, kafelki i manifest."""

import json

import numpy as np
import pytest

shapely = pytest.importorskip("shapely", reason="uv run --group geodata pytest")
pytest.importorskip("rasterio", reason="uv run --group geodata pytest")

from krakbus.ingest.lod1 import Building
from krakbus.viz import export_buildings as eb
from krakbus.viz.export_terrain import LOCAL_CRS, sha256
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON

BBOX = [565800, 243600, 566800, 244600]
X0, Z0, SIZE, GRID = -1000.0, -500.0, 40.0, 11  # krok 4 m
SOURCE = {"url": "u", "sha256": "s" * 64, "downloaded_at_utc": "t", "bytes": 1}


def normals(tris):
    """Normalna jak Mesh.RecalculateNormals w Unity: cross(v1 - v0, v2 - v0)."""
    return np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])


RENDERING = {
    "visibility_screen_height": 0.025,
    "shadow_screen_height": 0.18,
    "hysteresis_ratio": 0.8,
    "update_interval_s": 0.1,
}


def test_rendering_policy_is_optional_and_preserves_meshes(terrain, tmp_path):
    buildings = [local_building("policy", X0 + 1, Z0 + 1, 4)]
    legacy = export(tmp_path, terrain, buildings)
    configured = export(tmp_path, terrain, buildings, rendering=RENDERING)
    assert "rendering" not in legacy
    assert configured["rendering"] == RENDERING
    assert configured["meshes"] == legacy["meshes"]


@pytest.mark.parametrize(
    "change",
    [
        {"visibility_screen_height": 0},
        {"visibility_screen_height": float("nan")},
        {"shadow_screen_height": 0.01},
        {"hysteresis_ratio": 1},
        {"update_interval_s": -1},
        {"unexpected": 1},
    ],
)
def test_bad_rendering_policy_keeps_published_manifest(terrain, tmp_path, change):
    buildings = [local_building("policy", X0 + 1, Z0 + 1, 4)]
    export(tmp_path, terrain, buildings)
    path = tmp_path / "out" / "buildings.json"
    before = path.read_bytes()
    with pytest.raises(ValueError, match="rendering"):
        export(tmp_path, terrain, buildings, rendering=RENDERING | change)
    assert path.read_bytes() == before


def to_2180(coords):
    from rasterio.warp import transform

    xs, zs = zip(*coords)
    e, n = transform(LOCAL_CRS, "EPSG:2180", list(xs), list(zs))
    return list(zip(e, n))


def local_building(bid, x, z, size, base=200.0, top=212.0, holes=()):
    square = [(x, z), (x + size, z), (x + size, z + size), (x, z + size)]
    return Building(
        bid,
        shapely.Polygon(to_2180(square), [to_2180(h) for h in holes]),
        base,
        top,
        top - base,
    )


@pytest.fixture
def terrain(tmp_path):
    """Teren 40 x 40 m: wysokosc rosnie na wschod (0,1 m/wezel) i polnoc (1 m/wiersz)."""
    path = tmp_path / "terrain" / "terrain.json"
    path.parent.mkdir()
    rows, cols = np.mgrid[0:GRID, 0:GRID]
    heights = (199.5 + 0.1 * cols + 1.0 * rows).astype("<f4")
    valid = np.ones((GRID, GRID), dtype="uint8")
    valid[8:, 8:] = 0  # NE rog bez danych
    heights.tofile(path.parent / "h.f32")
    valid.tofile(path.parent / "h.mask")
    manifest = {
        "schema_version": 1,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "source_bbox": BBOX,
        "height_origin_m": 200.0,
        "x_min": X0,
        "z_min": Z0,
        "x_max": X0 + SIZE,
        "z_max": Z0 + SIZE,
        "grid_size": GRID,
        "heights_file": "h.f32",
        "valid_file": "h.mask",
    }
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def export(tmp_path, terrain, buildings, **kw):
    args = {
        "terrain_manifest": terrain,
        "bbox_2180": BBOX,
        "source": SOURCE,
        "sheets": ["1261_A.gml"],
        "crossing_bbox_edge": 2,
        "tile_size_m": 20,
        "base_margin_m": 0.2,
    }
    return eb.export_buildings(buildings, tmp_path / "out", **(args | kw))


def test_prism_walls_face_outward_and_roof_up():
    poly = shapely.Polygon(
        [(0, 0), (10, 0), (10, 10), (0, 10)], [[(4, 4), (6, 4), (6, 6), (4, 6)]]
    )
    walls, roof = eb.prism(poly, base_y=-1.0, top_y=12.0)
    assert walls.shape == (2 * 8, 3, 3)  # 4 sciany zewnetrzne + 4 dziedzinca
    n = normals(walls)
    assert np.allclose(n[:, 1], 0)
    probe = walls.mean(axis=1)[:, [0, 2]] + 0.01 * n[:, [0, 2]] / np.linalg.norm(
        n[:, [0, 2]], axis=1, keepdims=True
    )
    assert not shapely.contains_xy(poly, *probe.T).any()
    assert set(np.unique(walls[..., 1])) == {-1.0, 12.0}
    assert (normals(roof)[:, 1] > 0).all() and np.allclose(roof[..., 1], 12.0)
    area = 0.5 * np.abs(normals(roof)[:, 1]).sum()
    assert area == pytest.approx(100 - 4)


def test_mesh_roundtrip(tmp_path):
    walls, roof = eb.prism(shapely.box(0, 0, 3, 2), base_y=0.0, top_y=5.0)
    vertices, wall_idx, roof_idx = eb.pack_mesh(walls, roof)
    eb.write_mesh(tmp_path / "m.bin", vertices, wall_idx, roof_idx)
    v2, w2, r2 = eb.read_mesh(tmp_path / "m.bin")
    assert np.array_equal(vertices, v2) and np.array_equal(wall_idx, w2)
    assert np.array_equal(roof_idx, r2)
    assert vertices.dtype == np.dtype("<f4") and wall_idx.dtype == np.dtype("<i4")
    assert np.allclose(vertices[w2.reshape(-1, 3)], walls, atol=1e-5)
    size = 12 + 12 * len(vertices) + 4 * (len(wall_idx) + len(roof_idx))
    assert (tmp_path / "m.bin").stat().st_size == size


def test_base_reaches_lowest_terrain_under_footprint(tmp_path, terrain):
    # Obrys x 2..10, z 2..10: wezly kolumn 0..3, wierszy 0..3, min NMT 199,5 m.
    m = export(
        tmp_path,
        terrain,
        [local_building("a", X0 + 2, Z0 + 2, 8, base=200.4, top=215.0)],
    )
    vertices, walls, roof = eb.read_mesh(tmp_path / "out" / m["meshes"][0]["file"])
    assert vertices[walls, 1].min() == pytest.approx(199.5 - 0.2 - 200.0, abs=1e-4)
    assert vertices[roof, 1].max() == pytest.approx(15.0, abs=1e-4)
    # Podstawa LoD1 nizsza od terenu zostaje (nie podnosimy budynku).
    m = export(
        tmp_path,
        terrain,
        [local_building("a", X0 + 2, Z0 + 2, 8, base=198.0, top=215.0)],
    )
    vertices, walls, _ = eb.read_mesh(tmp_path / "out" / m["meshes"][0]["file"])
    assert vertices[walls, 1].min() == pytest.approx(198.0 - 0.2 - 200.0, abs=1e-4)


def test_skips_nodata_and_outside_terrain(tmp_path, terrain):
    m = export(
        tmp_path,
        terrain,
        [
            local_building("ok", X0 + 2, Z0 + 2, 8),
            local_building("nodata", X0 + 33, Z0 + 33, 5),
            local_building("outside", X0 + 38, Z0 + 2, 5),
        ],
    )
    assert m["counts"] == {
        "in_bbox": 3,
        "crossing_bbox_edge": 2,
        "skipped_nodata": 1,
        "skipped_outside_terrain": 1,
        "exported": 1,
        "with_courtyards": 0,
    }


def test_manifest_tiles_and_hashes(tmp_path, terrain):
    hole = [(X0 + 5, Z0 + 5), (X0 + 7, Z0 + 5), (X0 + 7, Z0 + 7), (X0 + 5, Z0 + 7)]
    buildings = [
        local_building("sw", X0 + 2, Z0 + 2, 8, holes=[hole]),
        local_building("se", X0 + 24, Z0 + 4, 6),
        local_building("nw", X0 + 4, Z0 + 24, 6),
    ]
    m = export(tmp_path, terrain, buildings)
    out = tmp_path / "out"
    assert json.loads((out / "buildings.json").read_text(encoding="utf-8")) == m
    assert m["schema_version"] == 1
    assert m["origin"] == {"lat": ORIGIN_LAT, "lon": ORIGIN_LON}
    assert m["terrain_manifest_sha256"] == sha256(terrain)
    assert m["vertical_datum"] == "PL-EVRF2007-NH" and m["height_origin_m"] == 200.0
    assert m["source"] | {"sheets": ["1261_A.gml"]} == m["source"]
    assert m["attribution"] == eb.ATTRIBUTION and m["license"] == "CC BY 4.0"
    assert m["counts"]["exported"] == 3 and m["counts"]["with_courtyards"] == 1
    assert sorted(tuple(e["tile"]) for e in m["meshes"]) == [(0, 0), (0, 1), (1, 0)]
    assert sum(e["buildings"] for e in m["meshes"]) == 3
    for e in m["meshes"]:
        assert sha256(out / e["file"]) == e["sha256"]
        v, w, r = eb.read_mesh(out / e["file"])
        assert (len(v), len(w), len(r)) == (
            e["vertices"],
            e["wall_indices"],
            e["roof_indices"],
        )
    point = m["control_points"][0]
    assert point["building_id"] == "sw"
    assert point["x"] == pytest.approx(X0 + 6, abs=0.05) and point[
        "z"
    ] == pytest.approx(Z0 + 6, abs=0.05)


def test_new_generation_removes_stale_files(tmp_path, terrain):
    first = export(tmp_path, terrain, [local_building("a", X0 + 2, Z0 + 2, 8)])
    second = export(
        tmp_path, terrain, [local_building("a", X0 + 2, Z0 + 2, 8, top=230.0)]
    )
    files = sorted(p.name for p in (tmp_path / "out").glob("buildings_*.bin"))
    assert files == sorted(e["file"] for e in second["meshes"])
    assert first["meshes"][0]["file"] != second["meshes"][0]["file"]


def test_rejects_terrain_for_other_bbox(tmp_path, terrain):
    with pytest.raises(ValueError, match="bbox"):
        export(tmp_path, terrain, [], bbox_2180=[0, 0, 1, 1])


@pytest.mark.parametrize("shape", ["courtyard", "concave"])
def test_nodata_outside_actual_footprint_does_not_remove_building(
    tmp_path, terrain, monkeypatch, shape
):
    # Local coordinates avoid projection roundoff at cell boundaries.
    monkeypatch.setattr(eb, "_to_local", lambda geoms: geoms)
    mask = np.ones((GRID, GRID), dtype="uint8")
    mask[5, 5] = 0  # Invalid cells [16,24]^2 relative to X0/Z0.
    mask.tofile(terrain.parent / "h.mask")
    if shape == "courtyard":
        poly = shapely.Polygon(
            [(2, 2), (38, 2), (38, 38), (2, 38)],
            [[(12, 12), (28, 12), (28, 28), (12, 28)]],
        )
    else:
        poly = shapely.Polygon([(2, 2), (38, 2), (38, 10), (10, 10), (10, 38), (2, 38)])
    from shapely.affinity import translate

    poly = translate(poly, xoff=X0, yoff=Z0)
    invalid_cells = shapely.box(X0 + 16, Z0 + 16, X0 + 24, Z0 + 24)
    assert not poly.intersects(invalid_cells)
    b = Building(shape, poly, 200, 215, 15)
    m = export(tmp_path, terrain, [b])
    assert m["counts"]["exported"] == 1
    assert m["counts"]["skipped_nodata"] == 0
    assert m["counts"]["with_courtyards"] == (shape == "courtyard")


def test_base_ignores_low_node_inside_courtyard(tmp_path, terrain, monkeypatch):
    monkeypatch.setattr(eb, "_to_local", lambda geoms: geoms)
    np.ones((GRID, GRID), dtype="uint8").tofile(terrain.parent / "h.mask")
    heights = np.full((GRID, GRID), 201.0, dtype="<f4")
    heights[5, 5] = 100.0  # In courtyard, no intersecting building cell uses it.
    heights.tofile(terrain.parent / "h.f32")
    from shapely.affinity import translate

    poly = translate(
        shapely.Polygon(
            [(2, 2), (38, 2), (38, 38), (2, 38)],
            [[(12, 12), (28, 12), (28, 28), (12, 28)]],
        ),
        xoff=X0,
        yoff=Z0,
    )
    m = export(tmp_path, terrain, [Building("hole", poly, 202, 215, 13)])
    vertices, walls, _ = eb.read_mesh(tmp_path / "out" / m["meshes"][0]["file"])
    assert vertices[walls, 1].min() == pytest.approx(0.8, abs=1e-4)


def test_nodata_in_cell_touching_building_wall_still_skips(
    tmp_path, terrain, monkeypatch
):
    monkeypatch.setattr(eb, "_to_local", lambda geoms: geoms)
    mask = np.ones((GRID, GRID), dtype="uint8")
    mask[2, 2] = 0
    mask.tofile(terrain.parent / "h.mask")
    poly = shapely.box(X0 + 2, Z0 + 2, X0 + 38, Z0 + 38)
    m = export(tmp_path, terrain, [Building("invalid", poly, 200, 215, 15)])
    assert m["counts"]["exported"] == 0
    assert m["counts"]["skipped_nodata"] == 1
