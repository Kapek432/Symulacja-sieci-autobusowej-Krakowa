import copy
import json

import pandas as pd
import pytest

from krakbus.viz.des_replay import build_positions, write_replay


def fixture():
    net = {
        "meta": {
            "schema_version": 1,
            "gtfs": "test.zip",
            "origin": {"lat": 50.0617, "lon": 19.9373},
        },
        "stops": [
            {"stop_id": k, "x": x, "z": z} for k, x, z in [("a", 0, 0), ("b", 100, 100)]
        ],
        "segments": [
            {
                "from_stop": "a",
                "to_stop": "b",
                "routes": ["179"],
                "points": [0, 0, 100, 0, 100, 100],
            }
        ],
    }
    ev = pd.DataFrame(
        [
            {
                "vehicle_id": "block",
                "trip_id": "t1",
                "route_id": "179",
                "stop_id": "a",
                "stop_sequence": 1,
                "arr_ts": 1000.0,
                "dep_ts": 1020.0,
                "arr_delay_s": 5.0,
                "dep_delay_s": 10.0,
            },
            {
                "vehicle_id": "block",
                "trip_id": "t1",
                "route_id": "179",
                "stop_id": "b",
                "stop_sequence": 2,
                "arr_ts": 1120.0,
                "dep_ts": 1130.0,
                "arr_delay_s": 20.0,
                "dep_delay_s": 30.0,
            },
        ]
    )
    meta = {
        "run_id": "demo",
        "seed": 7,
        "service_date": "2026-10-14",
        "gtfs_versions": ["test.zip"],
    }
    return ev, net, meta


def test_geometry_corners_dwell_and_provenance():
    ev, net, meta = fixture()
    rows, header = build_positions(ev, net, meta, step_s=10)
    by_t = rows.set_index("t")
    assert by_t.loc[1010, ["x", "z"]].tolist() == [0, 0]
    assert by_t.loc[1070, ["x", "z"]].tolist() == [100, 0]
    assert by_t.loc[1090, ["x", "z"]].tolist() == [100, 40]
    assert by_t.loc[1120, ["x", "z"]].tolist() == [100, 100]
    assert by_t.loc[1010, "status"] == 1
    assert by_t.loc[1010, "delay_s"] == 5
    assert by_t.loc[1030, "status"] == 2
    assert by_t.loc[1030, "delay_s"] == 10
    assert set(rows.source) == {"sim"}
    assert set(rows.vehicle_id) == {"block"}
    assert header["run_id"] == "demo" and header["seed"] == 7
    assert header["gtfs"] == "test.zip" and header["rows"] == len(rows)


def test_missing_segment_is_explicitly_hidden_not_a_straight_shortcut():
    ev, net, meta = fixture()
    net["segments"] = []
    rows, header = build_positions(ev, net, meta, step_s=10)
    assert not rows[(rows.t >= 1020) & (rows.t < 1120)].visible.any()
    assert rows[rows.t == 1120].visible.all()
    assert header["diagnostics"]["missing_segments"] == 1


def test_trip_change_waits_only_at_same_terminal_and_hides_disconnected_transfer():
    ev, net, meta = fixture()
    second = ev.copy()
    second["trip_id"] = "t2"
    second[["arr_ts", "dep_ts"]] += 300
    rows, header = build_positions(pd.concat([ev, second]), net, meta, step_s=10)
    assert not rows[(rows.t >= 1130) & (rows.t < 1300)].visible.any()
    assert header["diagnostics"]["disconnected_transfers"] == 1
    second.loc[0, "stop_id"] = "b"
    rows, _ = build_positions(pd.concat([ev, second]), net, meta, step_s=10)
    at = rows[rows.t == 1200].iloc[0]
    assert at.visible and at.layover and at.x == 100 and at.z == 100


def test_midnight_and_vertices_are_preserved_without_large_interpolation_gaps():
    ev, net, meta = fixture()
    midnight = pd.Timestamp("2026-10-14", tz="Europe/Warsaw").timestamp()
    ev[["arr_ts", "dep_ts"]] += midnight + 86400 - 1050
    rows, _ = build_positions(ev, net, meta, step_s=10)
    assert rows.sim_time_s.max() > 86400
    assert rows.t.diff().dropna().max() <= 10
    assert len(rows[(rows.x == 100) & (rows.z == 0)]) == 1


@pytest.mark.parametrize("mutation", ["time", "origin", "gtfs"])
def test_bad_time_or_incompatible_network_rejected(mutation):
    ev, net, meta = fixture()
    if mutation == "time":
        ev.loc[1, "arr_ts"] = 1010
    elif mutation == "origin":
        net["meta"]["origin"]["lat"] = 49
    else:
        net["meta"]["gtfs"] = "other.zip"
    with pytest.raises(ValueError):
        build_positions(ev, net, meta)


def test_write_roundtrip_keeps_original_event_export_and_network(tmp_path):
    ev, net, meta = fixture()
    before = copy.deepcopy(net)
    rows, header = build_positions(ev, net, meta)
    path = write_replay(rows, header, tmp_path, "sim_179")
    loaded = [json.loads(line) for line in path.read_text().splitlines()]
    assert len(loaded) == len(rows)
    assert all("visible" in row and row["run_id"] == "demo" for row in loaded)
    assert json.loads((tmp_path / "sim_179.meta.json").read_text())["source"] == "sim"
    assert net == before


def test_invalid_trip_is_reported_without_joining_across_it():
    ev, net, meta = fixture()
    bad = ev.copy()
    bad["trip_id"] = "bad"
    bad[["arr_ts", "dep_ts"]] += 150
    bad.loc[1, "arr_ts"] = bad.loc[0, "dep_ts"] - 1
    later = ev.copy()
    later["trip_id"] = "later"
    later[["arr_ts", "dep_ts"]] += 300
    rows, header = build_positions(pd.concat([ev, bad, later]), net, meta)
    assert "bad" not in set(rows.trip_id)
    assert header["diagnostics"]["invalid_trips"] == 1
    assert not rows[rows.t == 1130].visible.any()


def test_replay_cli_writes_loader_format_and_leaves_event_files(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    from krakbus.viz import export_unity

    ev, net, meta = fixture()
    run_dir = tmp_path / "sim" / "demo"
    run_dir.mkdir(parents=True)
    ev.to_parquet(run_dir / "events.parquet")
    (run_dir / "run.json").write_text(json.dumps(meta))
    network = tmp_path / "network.json"
    network.write_text(json.dumps(net))
    before = (run_dir / "events.parquet").read_bytes()
    monkeypatch.setattr(
        export_unity,
        "load_config",
        lambda: SimpleNamespace(
            data=SimpleNamespace(processed_dir=tmp_path, timezone="Europe/Warsaw")
        ),
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "export-unity",
            "--replay",
            "--sim",
            "demo",
            "--network",
            str(network),
            "--routes",
            "179",
        ],
    )
    export_unity.main()
    header = json.loads(
        (tmp_path / "unity_samples/demo_replay_179.meta.json").read_text()
    )
    assert header["run_id"] == "demo" and header["network_sha256"]
    assert (run_dir / "events.parquet").read_bytes() == before


def test_rejected_overlap_does_not_allow_a_third_trip_to_overwrite_valid_samples():
    ev, net, meta = fixture()
    bad = ev.copy()
    bad["trip_id"] = "bad"
    bad[["arr_ts", "dep_ts"]] += 40
    third = ev.copy()
    third["trip_id"] = "third"
    third[["arr_ts", "dep_ts"]] += 80
    rows, header = build_positions(pd.concat([ev, bad, third]), net, meta)
    assert set(rows.trip_id) == {"t1"}
    assert header["diagnostics"]["invalid_trips"] == 2


def test_replay_preserves_model_variant():
    ev, net, run = fixture()
    run |= {
        "model_variant": "chronological-v1",
        "model": {"min_travel_s": 1.0},
        "scenario_pair_id": "pair",
        "scenario_name": "Bazowy",
    }
    _, meta = build_positions(ev, net, run)
    assert meta["model_variant"] == "chronological-v1"
    assert meta["min_travel_s"] == 1.0
    assert meta["scenario_pair_id"] == "pair"
    assert meta["scenario_name"] == "Bazowy"
