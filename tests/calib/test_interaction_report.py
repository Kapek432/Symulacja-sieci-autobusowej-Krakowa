import pandas as pd
import pytest
import yaml

from krakbus.calib.interaction_report import prepare_inputs
from krakbus.calib.snapshot import create_snapshot, verify_snapshot
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.sim.params import SimConfig
from krakbus.sim.run import simulate
from tests.sim.conftest import DATE, TRIPS, TZ, make_schedule, zero_model


def source_snapshot(tmp_path, corrupt=False, missing=False):
    net = build_network(index_schedule(make_schedule(TRIPS)), DATE, TZ)
    cfg = SimConfig({}, zero_model(), "delta", 0)
    ev, _ = simulate(net, cfg, None, "test", 0, "fast", None)
    ev["arr_good"] = True
    ev["dep_good"] = True
    extra = ev.iloc[[0]].copy()
    extra["arr_good"] = False
    extra["arr_ts"] += 10
    extra["arr_delay_s"] = 10.0
    extra["dep_ts"] += 50
    extra["dep_delay_s"] = 50.0
    ev = pd.concat([ev, extra], ignore_index=True)
    if corrupt:
        ev.loc[0, "stop_sequence"] = 999
    if missing:
        ev.loc[ev.trip_id.eq("A0") & ev.stop_sequence.eq(2), "arr_good"] = False
        ev = ev.astype({"arr_delay_s": "Float64", "dep_delay_s": "Float64"})
    snapshot = create_snapshot(
        tmp_path,
        "snapshot",
        {
            "partition": "calib",
            "split": {"calib": [DATE], "valid": []},
            "routes": ["A", "B"],
            "networks": {DATE: {"day_start": net.day_start}},
        },
        {
            f"network/{DATE}/trips.parquet": net.trips.reset_index(),
            f"network/{DATE}/stop_times.parquet": net.stop_times,
            f"network/{DATE}/segments.parquet": net.segments.reset_index(),
            f"raw/events/{DATE}.parquet": ev,
        },
        {},
    )
    return snapshot, net


def test_preparation_uses_frozen_raw_events_and_independent_quality_flags(tmp_path):
    snapshot, net = source_snapshot(tmp_path)
    canonical, plan, coverage = prepare_inputs(snapshot, ["A"])
    assert set(canonical.route_id) == {"A"}
    assert set(plan.route_id) == {"A"}
    first = canonical.loc[
        canonical.trip_id.eq("A0") & canonical.stop_sequence.eq(1)
    ].iloc[0]
    assert first.arr_ts == net.day_start + 21600
    assert first.dep_ts == net.day_start + 21650
    assert first.is_first and not first.is_last
    assert coverage["days"] == [DATE]
    assert coverage["ambiguous_trips"] == 0
    assert len(canonical) == len(plan)
    with pytest.raises(ValueError, match="zakresem"):
        prepare_inputs(snapshot, ["194"])


def test_preparation_rejects_mismatching_gtfs_keys_instead_of_inner_join(tmp_path):
    snapshot, _ = source_snapshot(tmp_path, corrupt=True)
    with pytest.raises(ValueError, match="GTFS"):
        prepare_inputs(snapshot, ["A"])


def test_missing_nullable_arrivals_are_counted_instead_of_skipped_by_sum(tmp_path):
    snapshot, _ = source_snapshot(tmp_path, missing=True)
    canonical, _, coverage = prepare_inputs(snapshot, ["A"])
    assert canonical.arr_ts.isna().sum() == 1
    assert coverage["missing_arrivals"] == 1
    assert coverage["missing_departures"] == 0


def test_report_pins_inputs_and_remains_immutable(tmp_path):
    from krakbus.calib.interaction_report import main, report

    snapshot, _ = source_snapshot(tmp_path)
    settings = {
        "excluded_routes": ["194"],
        "window_s": 7200,
        "min_group_n": 1,
        "min_rows": 1,
        "bootstrap_replicates": 32,
        "bootstrap_seed": 941,
        "schedule_min_s": 5,
        "schedule_max_s": 3600,
        "error_clip_s": 900,
        "dwell_max_s": 900,
        "headway_max_s": 3600,
        "short_headway_s": 120,
        "blocking_gap_s": 30,
        "control_gap_min_s": 120,
        "control_gap_max_s": 600,
    }
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({"calibration": {"interactions": settings}}))
    directory = tmp_path / "analysis"
    path = report(snapshot, directory, config, ["A", "B"])
    meta = verify_snapshot(path)["metadata"]
    assert meta["partition"] == "calib" and meta["freeze_performed"] is False
    assert meta["coverage"]["days"] == [DATE]
    assert (path / "regressions.parquet").is_file()
    assert (path / "interactions.png").is_file()
    assert (path / "interactions.pdf").is_file()
    assert (path / "config.yaml").read_text() == config.read_text()
    main(["--output", str(directory), "--verify"])
    with pytest.raises(ValueError, match="niezmienny"):
        report(snapshot, directory, config, ["A", "B"])
