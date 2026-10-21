import json

import pytest

from krakbus.viz.city.bundle import load_complete, publish_city, work_identity


def test_failed_publish_preserves_previous_city(tmp_path):
    dest = tmp_path / "dest"
    dest.mkdir()
    old = b'{"generation":"old"}'
    (dest / "city.json").write_bytes(old)
    stage = tmp_path / "stage"
    stage.mkdir()
    (stage / "city.json").write_text(json.dumps({"schema_version": 1}))
    with pytest.raises(ValueError):
        publish_city(stage, dest)
    assert (dest / "city.json").read_bytes() == old


def test_runtime_budgets_do_not_invalidate_raster_geometry_cache():
    a = {
        "levels": [{"grid_size": 257}],
        "runtime": {"geometry_budget_mib": 128},
        "download_workers": 1,
    }
    b = a | {
        "runtime": {"geometry_budget_mib": 256},
        "download_workers": 4,
        "source_timeout_s": 120,
        "source_attempts": 3,
    }
    assert work_identity(a, "a" * 64, None) == work_identity(b, "a" * 64, None)
    assert work_identity(a, "a" * 64, None) != work_identity(a, "b" * 64, None)


def test_completed_bundle_resume_rechecks_hashes(tmp_path):
    from test_rasters import SETTINGS, sources

    from krakbus.viz.city.layers import export_osm_tile
    from krakbus.viz.city.rasters import export_raster_tile

    stage = tmp_path / "work"
    dest = tmp_path / "dest"
    tile = {"id": "0_0", "ix": 0, "iz": 0, "rect": [0, 0, 100, 100]}
    settings = SETTINGS | {
        "osm_settings": {"widths_m": {}, "lane_width_m": 3, "casing_m": 0.75}
    }
    r = export_raster_tile(tile, sources(tmp_path), settings, stage)
    layers = export_osm_tile(tile, [], r, settings, stage)
    for a, b in zip(r["levels"], layers, strict=True):
        a["osm"] = b["osm"]
        a["files"].update(b["files"])
    m = {
        "schema_version": 1,
        "origin": {"lat": 50.0617, "lon": 19.9373},
        "vertical_datum": "PL-EVRF2007-NH",
        "height_origin_m": 200,
        "tile_size_m": 100,
        "local_rect": [0, 0, 100, 100],
        "levels": SETTINGS["levels"],
        "tiles": [r],
        "complete": True,
        "build_identity": "identity",
        "runtime": {},
    }
    (stage / "city.json").write_text(json.dumps(m))
    published = publish_city(stage, dest)
    assert load_complete(dest, "identity", {})["generation"] == published["generation"]
    assert load_complete(dest, "different", {}) is None
    data = dest / published["generation"] / r["levels"][0]["heights"]
    data.write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="uszkodzony"):
        load_complete(dest, "identity", {})


def test_resume_rejects_changed_exporter_dependencies(tmp_path, monkeypatch):
    from krakbus.viz.city import bundle

    manifest = {
        "build_identity": "id",
        "runtime": {},
        "complete": True,
        "generation": "generations/old",
        "exporter": {"network_sha256": "old"},
    }
    (tmp_path / "city.json").write_text(json.dumps(manifest))
    monkeypatch.setattr(bundle, "check_coverage", lambda *args: {"complete": True})
    assert load_complete(tmp_path, "id", {}, {"network_sha256": "new"}) is None
    assert load_complete(tmp_path, "id", {}, {"network_sha256": "old"}) == manifest


def test_exporter_fingerprint_tracks_network_and_raster_content(tmp_path):
    from krakbus.viz.city.cli import exporter_dependencies

    network = tmp_path / "network.json"
    raster = tmp_path / "source.tif"
    network.write_text("first")
    raster.write_bytes(b"source")
    settings = {"network_file": str(network)}
    sources = {"0_0": {"nmt": [str(raster)], "ortho": []}}
    before = exporter_dependencies(settings, sources)
    network.write_text("second")
    changed = exporter_dependencies(settings, sources)
    assert before["network_sha256"] != changed["network_sha256"]
    raster.write_bytes(b"changed")
    assert (
        changed["sources_sha256"]
        != exporter_dependencies(settings, sources)["sources_sha256"]
    )
