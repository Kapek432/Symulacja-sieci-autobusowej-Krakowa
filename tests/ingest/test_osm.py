"""Snapshot OSM: wycinek bbox z PBF, wielokaty z otworami, cache i SHA."""

import hashlib

import pytest

osmium = pytest.importorskip("osmium", reason="uv run --group geodata pytest")
shapely = pytest.importorskip("shapely")
from osmium.osm.mutable import Node, Relation, Way

from krakbus.ingest import osm

BBOX_2180 = [565800, 243600, 566800, 244600]
BBOX_WGS84 = (19.91948, 50.05590, 19.93364, 50.06502)
TIMESTAMP = "2026-10-19T20:21:00Z"


@pytest.fixture
def osm_file(tmp_path):
    path = tmp_path / "test.osm.pbf"
    header = osmium.io.Header()
    header.set("osmosis_replication_timestamp", TIMESTAMP)
    nodes = {
        # droga w bbox, droga przez brzeg, droga poza bbox
        1: (19.9250, 50.0600),
        2: (19.9260, 50.0600),
        3: (19.9300, 50.0610),
        4: (19.9400, 50.0610),
        5: (19.9500, 50.0700),
        6: (19.9510, 50.0700),
        # park
        10: (19.9220, 50.0580),
        11: (19.9230, 50.0580),
        12: (19.9230, 50.0590),
        13: (19.9220, 50.0590),
        # woda z wyspa
        20: (19.9270, 50.0620),
        21: (19.9290, 50.0620),
        22: (19.9290, 50.0635),
        23: (19.9270, 50.0635),
        24: (19.9276, 50.0624),
        25: (19.9284, 50.0624),
        26: (19.9284, 50.0631),
        27: (19.9276, 50.0631),
        # plac pieszy (droga zamknieta z area=yes) i relacja multipolygon z highway
        30: (19.9240, 50.0570),
        31: (19.9250, 50.0570),
        32: (19.9250, 50.0577),
        33: (19.9240, 50.0577),
        40: (19.9300, 50.0570),
        41: (19.9310, 50.0570),
        42: (19.9310, 50.0577),
        43: (19.9300, 50.0577),
    }
    with osmium.SimpleWriter(str(path), header=header) as w:
        for i, (lon, lat) in nodes.items():
            w.add_node(Node(id=i, location=(lon, lat), version=1))
        w.add_way(Way(id=1, nodes=[1, 2], tags={"highway": "residential"}, version=1))
        w.add_way(Way(id=2, nodes=[3, 4], tags={"highway": "primary"}, version=1))
        w.add_way(Way(id=3, nodes=[5, 6], tags={"highway": "service"}, version=1))
        w.add_way(
            Way(id=4, nodes=[10, 11, 12, 13, 10], tags={"leisure": "park"}, version=1)
        )
        w.add_way(Way(id=5, nodes=[20, 21, 22, 23, 20], version=1))
        w.add_way(Way(id=6, nodes=[24, 25, 26, 27, 24], version=1))
        w.add_way(Way(id=7, nodes=[10, 11, 12], tags={"building": "yes"}, version=1))
        w.add_way(
            Way(
                id=8,
                nodes=[30, 31, 32, 33, 30],
                tags={"highway": "pedestrian", "area": "yes"},
                version=1,
            )
        )
        w.add_way(Way(id=9, nodes=[40, 41, 42, 43, 40], version=1))
        w.add_relation(
            Relation(
                id=2,
                members=[("w", 9, "outer")],
                tags={
                    "type": "multipolygon",
                    "highway": "footway",
                    "area:highway": "footway",
                },
                version=1,
            )
        )
        w.add_relation(
            Relation(
                id=1,
                members=[("w", 5, "outer"), ("w", 6, "inner")],
                tags={"type": "multipolygon", "natural": "water"},
                version=1,
            )
        )
    return path


def meta_for(path, sha="abc"):
    return {
        "path": str(path),
        "url": "u",
        "sha256": sha,
        "downloaded_at_utc": "t",
        "data_timestamp": TIMESTAMP,
    }


def test_extract_keeps_inside_and_crossing(osm_file):
    feats, ts = osm.extract_features(osm_file, BBOX_WGS84)
    ids = {f.osm_id for f in feats}
    assert {"w1", "w2"} <= ids and "w3" not in ids
    assert ts == TIMESTAMP


def test_multipolygon_keeps_hole(osm_file):
    feats, _ = osm.extract_features(osm_file, BBOX_WGS84)
    water = next(f for f in feats if f.tags.get("natural") == "water")
    assert water.geometry.geom_type in ("Polygon", "MultiPolygon")
    assert len(shapely.get_parts(water.geometry)[0].interiors) == 1


def test_closed_area_way_is_polygon_once(osm_file):
    feats, _ = osm.extract_features(osm_file, BBOX_WGS84)
    parks = [f for f in feats if f.tags.get("leisure") == "park"]
    assert len(parks) == 1 and parks[0].geometry.geom_type in (
        "Polygon",
        "MultiPolygon",
    )


def test_features_without_keys_are_dropped(osm_file):
    feats, _ = osm.extract_features(osm_file, BBOX_WGS84)
    assert all(set(f.tags) & set(osm.KEYS) for f in feats)


def test_snapshot_cache_reused(osm_file, tmp_path, monkeypatch):
    first, _ = osm.load_snapshot(meta_for(osm_file), BBOX_2180, tmp_path / "s")
    monkeypatch.setattr(osm, "extract_features", lambda *a: pytest.fail("cache miss"))
    feats, snap = osm.load_snapshot(meta_for(osm_file), BBOX_2180, tmp_path / "s")
    assert snap["pbf_sha256"] == "abc" and snap["feature_count"] == len(feats) == len(
        first
    )
    assert {f.osm_id for f in feats} == {f.osm_id for f in first}
    assert snap["data_timestamp"] == TIMESTAMP and list(snap["keys"]) == list(osm.KEYS)


def test_snapshot_rebuilt_for_other_pbf(osm_file, tmp_path, monkeypatch):
    osm.load_snapshot(meta_for(osm_file), BBOX_2180, tmp_path / "s")
    calls = []
    real = osm.extract_features
    monkeypatch.setattr(osm, "extract_features", lambda *a: calls.append(1) or real(*a))
    osm.load_snapshot(meta_for(osm_file, sha="other"), BBOX_2180, tmp_path / "s")
    assert calls == [1]


def test_ensure_pbf_uses_existing_file_and_checks_sha(osm_file):
    meta = osm.ensure_pbf("http://unused", osm_file, expected_sha256=None)
    assert meta["sha256"] == hashlib.sha256(osm_file.read_bytes()).hexdigest()
    assert meta["data_timestamp"] == TIMESTAMP
    with pytest.raises(ValueError, match="SHA-256"):
        osm.ensure_pbf("http://unused", osm_file, expected_sha256="0" * 64)


def test_highway_area_way_emitted_once_as_polygon(osm_file):
    feats, _ = osm.extract_features(osm_file, BBOX_WGS84)
    square = [f for f in feats if f.tags.get("highway") == "pedestrian"]
    assert len(square) == 1
    assert square[0].geometry.geom_type in ("Polygon", "MultiPolygon")


def test_highway_multipolygon_relation_is_kept(osm_file):
    feats, _ = osm.extract_features(osm_file, BBOX_WGS84)
    rel = [f for f in feats if "area:highway" in f.tags]
    assert len(rel) == 1 and rel[0].geometry.geom_type in ("Polygon", "MultiPolygon")


def test_snapshot_rebuilt_after_extractor_change(osm_file, tmp_path, monkeypatch):
    osm.load_snapshot(meta_for(osm_file), BBOX_2180, tmp_path / "s")
    calls = []
    real = osm.extract_features
    monkeypatch.setattr(osm, "extract_features", lambda *a: calls.append(1) or real(*a))
    monkeypatch.setattr(osm, "EXTRACT_VERSION", osm.EXTRACT_VERSION + 1)
    osm.load_snapshot(meta_for(osm_file), BBOX_2180, tmp_path / "s")
    assert calls == [1]


@pytest.mark.parametrize("failure", ["network", "sha", "header"])
def test_failed_refresh_preserves_pbf_and_metadata(osm_file, monkeypatch, failure):
    osm.ensure_pbf("unused", osm_file, expected_sha256=None)
    sidecar = osm_file.with_name(osm_file.name + ".meta.json")
    original, metadata = osm_file.read_bytes(), sidecar.read_bytes()

    def download(url, target):
        target.write_bytes(b"replacement")
        if failure == "network":
            raise OSError("offline")

    monkeypatch.setattr(osm, "_download", download)
    if failure == "header":
        def bad_header(path):
            raise RuntimeError("bad PBF")

        monkeypatch.setattr(osm, "_header_timestamp", bad_header)
    expected = hashlib.sha256(original).hexdigest() if failure == "sha" else None
    with pytest.raises((OSError, ValueError, RuntimeError)):
        osm.ensure_pbf("unused", osm_file, expected_sha256=expected, refresh=True)
    assert osm_file.read_bytes() == original
    assert sidecar.read_bytes() == metadata
    assert not list(osm_file.parent.glob(".pbf-*"))


def test_successful_refresh_replaces_pbf_and_metadata(osm_file, monkeypatch):
    osm.ensure_pbf("old", osm_file, expected_sha256=None)
    replacement = osm_file.read_bytes() + b"new snapshot"
    monkeypatch.setattr(osm, "_download", lambda url, target: target.write_bytes(replacement))
    monkeypatch.setattr(osm, "_header_timestamp", lambda p: "new timestamp")
    expected = hashlib.sha256(replacement).hexdigest()
    meta = osm.ensure_pbf("new", osm_file, expected_sha256=expected, refresh=True)
    assert osm_file.read_bytes() == replacement
    assert meta["sha256"] == expected and meta["data_timestamp"] == "new timestamp"
    assert meta["url"] == "new"
