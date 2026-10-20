"""Paczka OSM dla Unity: trojkaty w komorkach terenu, otwory, kafelki i manifest."""

import json
import math

import numpy as np
import pytest

shapely = pytest.importorskip("shapely", reason="uv run --group geodata pytest")

from krakbus.ingest.osm import Feature
from krakbus.viz import export_osm as eo
from krakbus.viz.export_terrain import sha256
from krakbus.viz.geo import EARTH_R, ORIGIN_LAT, ORIGIN_LON

BBOX = [565800, 243600, 566800, 244600]
WIDTHS = {"residential": 6, "footway": 2.2}
SNAPSHOT = {
    "url": "u",
    "data_timestamp": "2026-10-19T20:21:00Z",
    "downloaded_at_utc": "t",
    "pbf_sha256": "p" * 64,
    "features_sha256": "f" * 64,
    "feature_count": 3,
}


def area(t):
    """Pole ze znakiem trojkatow (n, 3, 2) w plaszczyznie x-z."""
    a, b, c = t[:, 0], t[:, 1], t[:, 2]
    return 0.5 * (
        (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1])
        - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0])
    )


def lonlat(x, z):
    lon = ORIGIN_LON + math.degrees(x / (EARTH_R * math.cos(math.radians(ORIGIN_LAT))))
    return lon, ORIGIN_LAT + math.degrees(z / EARTH_R)


@pytest.fixture
def terrain(tmp_path):
    path = tmp_path / "terrain" / "terrain.json"
    path.parent.mkdir()
    manifest = {
        "schema_version": 1,
        "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
        "source_bbox": BBOX,
        "x_min": 0.0,
        "z_min": 0.0,
        "x_max": 20.0,
        "z_max": 20.0,
        "grid_size": 11,
    }
    path.write_text(json.dumps(manifest), encoding="utf-8")
    return path


def features():
    road = shapely.LineString(
        [lonlat(1, 14), lonlat(19, 14)]
    )  # pas z 11..17: jeden wiersz kafelkow
    park = shapely.Polygon([lonlat(2, 2), lonlat(8, 2), lonlat(8, 8), lonlat(2, 8)])
    return [
        Feature("w1", {"highway": "residential"}, road),
        Feature("a2", {"leisure": "park"}, park),
    ]


def export(tmp_path, terrain, **kw):
    args = {
        "terrain_manifest": terrain,
        "bbox_2180": BBOX,
        "snapshot": SNAPSHOT,
        "tile_size_m": 10,
        "widths": WIDTHS,
        "lane_width_m": 3.0,
        "casing_m": 0.75,
    }
    return eo.export_osm(features(), tmp_path / "out", **(args | kw))


def test_triangles_fit_in_one_cell():
    tris = eo.triangulate(
        shapely.box(0.5, 0.5, 9.5, 3.5), rect=(0, 0, 10, 10), step=2.0
    )
    centre = (np.floor(tris.mean(axis=1) / 2.0) * 2.0 + 1.0)[:, None, :]
    assert np.all(np.abs(tris - centre) <= 1.0 + 1e-9)
    assert np.isclose(np.abs(area(tris)).sum(), 9 * 3)


def test_hole_not_covered():
    ring = shapely.Polygon(
        [(0, 0), (8, 0), (8, 8), (0, 8)], [[(3, 3), (5, 3), (5, 5), (3, 5)]]
    )
    tris = eo.triangulate(ring, rect=(0, 0, 10, 10), step=2.0)
    assert not shapely.contains_xy(shapely.box(3, 3, 5, 5), *tris.mean(axis=1).T).any()
    assert np.isclose(np.abs(area(tris)).sum(), 64 - 4)


def test_clip_keeps_part_inside():
    tris = eo.triangulate(shapely.box(-5, 2, 4, 4), rect=(0, 0, 10, 10), step=2.0)
    assert tris[..., 0].min() >= 0 and np.isclose(np.abs(area(tris)).sum(), 8)


def test_empty_geometry_gives_no_triangles():
    tris = eo.triangulate(shapely.GeometryCollection(), rect=(0, 0, 10, 10), step=2.0)
    assert tris.shape == (0, 3, 2)


def test_mesh_roundtrip_and_unity_winding(tmp_path):
    v, i = eo.pack_mesh(
        eo.triangulate(shapely.box(0, 0, 4, 4), rect=(0, 0, 10, 10), step=2.0)
    )
    assert v.dtype == np.dtype("<f4") and i.dtype == np.dtype("<i4")
    assert len(v) < len(i)  # wspolne wierzcholki sa deduplikowane
    eo.write_mesh(tmp_path / "m.bin", v, i)
    v2, i2 = eo.read_mesh(tmp_path / "m.bin")
    assert np.array_equal(v, v2) and np.array_equal(i, i2)
    # Unity: przod trojkata zgodnie z ruchem wskazowek zegara patrzac z gory (jak TerrainView).
    assert (area(v[i.reshape(-1, 3)].astype(float)) < 0).all()
    assert (tmp_path / "m.bin").stat().st_size == 8 + 8 * len(v) + 4 * len(i)


def test_manifest_and_hashes(tmp_path, terrain):
    m = export(tmp_path, terrain)
    out = tmp_path / "out"
    saved = json.loads((out / "osm.json").read_text(encoding="utf-8"))
    assert saved == m
    assert m["schema_version"] == 1 and m["origin"] == {
        "lat": ORIGIN_LAT,
        "lon": ORIGIN_LON,
    }
    assert m["local_rect"] == {"x_min": 0.0, "z_min": 0.0, "x_max": 20.0, "z_max": 20.0}
    assert m["source_bbox"] == BBOX and m["grid_step_m"] == pytest.approx([2.0, 2.0])
    assert m["terrain_manifest_sha256"] == sha256(terrain)
    assert (
        m["attribution"] == "© OpenStreetMap contributors"
        and m["license"] == "ODbL 1.0"
    )
    assert m["layers"] == ["green", "water", "footway", "road_casing", "road"]
    assert m["snapshot"] == {
        k: SNAPSHOT[k]
        for k in (
            "url",
            "data_timestamp",
            "downloaded_at_utc",
            "pbf_sha256",
            "features_sha256",
        )
    }
    layers = {e["layer"] for e in m["meshes"]}
    assert layers == {"green", "road_casing", "road"}
    assert len({tuple(e["tile"]) for e in m["meshes"] if e["layer"] == "road"}) == 2
    for e in m["meshes"]:
        v, i = eo.read_mesh(out / e["file"])
        assert (len(v), len(i)) == (e["vertices"], e["indices"]) and len(i) > 0
        assert sha256(out / e["file"]) == e["sha256"]
        assert e["file"].startswith("osm_") and e["file"].endswith(f"_{e['layer']}.bin")
    assert not list(out.glob(".staging-*"))


def test_bbox_mismatch_refused(tmp_path, terrain):
    with pytest.raises(ValueError, match="bbox"):
        export(tmp_path, terrain, bbox_2180=[565800, 243600, 567800, 244600])


def test_origin_mismatch_refused(tmp_path, terrain):
    data = json.loads(terrain.read_text(encoding="utf-8"))
    data["origin"]["lat"] = 50.1
    terrain.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="origin"):
        export(tmp_path, terrain)


def test_missing_terrain_refused(tmp_path):
    with pytest.raises(ValueError, match="export-terrain"):
        export(tmp_path, tmp_path / "missing" / "terrain.json")


def test_same_input_same_generation(tmp_path, terrain):
    first = {e["file"] for e in export(tmp_path, terrain)["meshes"]}
    second = {e["file"] for e in export(tmp_path, terrain)["meshes"]}
    assert first == second
    assert {p.name for p in (tmp_path / "out").glob("osm_*.bin")} == first


def test_triangles_fit_in_one_terrain_triangle():
    # Teren dzieli komorke przekatna SW-NE (TerrainSurface.TryHeight): trojkat warstwy
    # przecinajacy ja moglby zejsc pod powierzchnie na wypuklym terenie.
    tris = eo.triangulate(
        shapely.box(0.3, 0.3, 5.7, 5.7), rect=(0, 0, 10, 10), step=2.0
    )
    cell = np.floor(tris.mean(axis=1) / 2.0)
    f = tris / 2.0 - cell[:, None, :]  # wspolrzedne w komorce 0..1
    side = np.sign((f[..., 0] - f[..., 1]).sum(axis=1))
    assert np.all((f[..., 0] - f[..., 1]) * side[:, None] >= -1e-9)
    assert np.isclose(np.abs(area(tris)).sum(), 5.4 * 5.4)


def test_non_square_terrain_cells():
    # Prostokat terenu nie jest kwadratem (realnie 3,9446 x 3,9557 m): kazda os ma wlasny krok.
    tris = eo.triangulate(
        shapely.box(0, 0, 10, 12), rect=(0, 0, 10, 12), step=(2.0, 2.4)
    )
    f = tris / [2.0, 2.4]
    cell = np.floor(f.mean(axis=1))
    local = f - cell[:, None, :]
    assert np.all((local >= -1e-9) & (local <= 1 + 1e-9))
    side = np.sign((local[..., 0] - local[..., 1]).sum(axis=1))
    assert np.all((local[..., 0] - local[..., 1]) * side[:, None] >= -1e-9)


def test_manifest_steps_follow_terrain_axes(tmp_path, terrain):
    data = json.loads(terrain.read_text(encoding="utf-8"))
    data["z_max"] = 24.0
    terrain.write_text(json.dumps(data), encoding="utf-8")
    assert export(tmp_path, terrain)["grid_step_m"] == pytest.approx([2.0, 2.4])
