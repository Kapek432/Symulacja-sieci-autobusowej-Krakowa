import json

import numpy as np
import pytest

shapely = pytest.importorskip("shapely", reason="uv run --group geodata pytest")
pytest.importorskip("rasterio", reason="uv run --group geodata pytest")

from krakbus.ingest.lod1 import Building
from krakbus.viz import export_buildings as eb
from krakbus.viz.export_terrain import sha256


@pytest.fixture
def city(tmp_path):
    root = tmp_path / "city" / "generations" / "test"
    root.mkdir(parents=True)
    manifest = {
        "schema_version": 1,
        "origin": {"lat": 50.0617, "lon": 19.9373},
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": 200,
        "local_rect": [0, 0, 160, 80],
        "tile_size_m": 80,
        "levels": [
            {"grid_size": 9, "texture_size": 32},
            {"grid_size": 5, "texture_size": 16},
        ],
        "generation": "generations/test",
        "tiles": [],
    }
    for ix in range(2):
        tile = {
            "id": f"{ix}_0",
            "ix": ix,
            "iz": 0,
            "rect": [ix * 80, 0, (ix + 1) * 80, 80],
            "source_bbox": [100 + ix * 80, 100, 180 + ix * 80, 180],
            "levels": [],
        }
        for lod, n in enumerate([9, 5]):
            prefix = f"{ix}_{lod}"
            np.full((n, n), 205.0 if lod == 0 else 202.0, dtype="<f4").tofile(
                root / (prefix + ".f32")
            )
            np.ones((n, n), dtype="uint8").tofile(root / (prefix + ".mask"))
            (root / (prefix + ".png")).write_bytes(b"not used")
            (root / (prefix + ".json")).write_text("{}")
            level = dict(
                zip(
                    ["heights", "mask", "texture", "osm"],
                    [prefix + s for s in [".f32", ".mask", ".png", ".json"]],
                )
            )
            level["files"] = {
                f: {"sha256": sha256(root / f), "bytes": (root / f).stat().st_size}
                for f in level.values()
            }
            tile["levels"].append(level)
        manifest["tiles"].append(tile)
    path = root.parents[1] / "city.json"
    path.write_text(json.dumps(manifest))
    return path


def export(city, tmp_path, monkeypatch, polygon):
    monkeypatch.setattr(eb, "_to_local", lambda geoms: geoms)
    return eb.export_buildings(
        [Building("city", polygon, 206, 220, 14)],
        tmp_path / "out",
        terrain_manifest=None,
        city_manifest=city,
        bbox_2180=[100, 100, 260, 180],
        source={"sha256": "s"},
        sheets=[],
        crossing_bbox_edge=0,
        tile_size_m=40,
        base_margin_m=0.2,
    )


def test_cross_tile_building_uses_city_identity_and_lowest_lod(
    city, tmp_path, monkeypatch
):
    m = export(city, tmp_path, monkeypatch, shapely.box(70, 15, 90, 25))
    assert m["counts"]["exported"] == 1
    assert m["surface_kind"] == "city"
    assert m["city_manifest_sha256"] == sha256(city)
    assert "terrain_manifest_sha256" not in m
    v, w, r = eb.read_mesh(tmp_path / "out" / m["meshes"][0]["file"])
    assert v[w, 1].min() == pytest.approx(1.8, abs=1e-4)
    assert v[r, 1].max() == pytest.approx(20)


def test_corrupted_city_heights_rejected_before_publishing(city, tmp_path, monkeypatch):
    m = json.loads(city.read_text())
    root = city.parent / m["generation"]
    (root / m["tiles"][0]["levels"][0]["heights"]).write_bytes(b"bad")
    with pytest.raises(ValueError, match="uszkodzony"):
        export(city, tmp_path, monkeypatch, shapely.box(15, 15, 25, 25))
    assert not (tmp_path / "out" / "buildings.json").exists()


def test_missing_selected_city_tile_does_not_export_building(
    city, tmp_path, monkeypatch
):
    m = json.loads(city.read_text())
    m["tiles"] = m["tiles"][:1]
    city.write_text(json.dumps(m))
    result = export(city, tmp_path, monkeypatch, shapely.box(70, 15, 90, 25))
    assert result["counts"]["exported"] == 0
    assert result["counts"]["skipped_outside_terrain"] == 1
