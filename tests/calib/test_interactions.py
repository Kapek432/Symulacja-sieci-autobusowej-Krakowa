"""Guards against FE confounding, future/same-bus predecessors and bridged gaps."""

import numpy as np
import pandas as pd
import pytest

from krakbus.calib.interactions import (
    actual_headways,
    fixed_effect_slope,
    headway_error_segments,
    interaction_analysis,
)


def test_day_bootstrap_and_within_effects_remove_between_stop_confounding():
    rows = []
    for day, slope in [("d1", 2.0), ("d2", 4.0)]:
        for stop, shift, intercept in [("a", 0, 100), ("b", 10, 1000)]:
            for x in range(3):
                rows.append(
                    {
                        "service_date": day,
                        "stop_id": stop,
                        "window": 0,
                        "x": x + shift,
                        "y": slope * (x + shift) + intercept,
                    }
                )
    data = pd.DataFrame(rows)
    result = fixed_effect_slope(
        data,
        "y",
        "x",
        ["service_date", "stop_id", "window"],
        min_group_n=3,
        min_rows=6,
        bootstrap_replicates=128,
        seed=941,
    )
    assert result["beta"] == pytest.approx(3.0)
    assert result["ci_low"] == pytest.approx(2.0)
    assert result["ci_high"] == pytest.approx(4.0)
    assert result["n_days"] == 2 and result["n"] == 12
    assert result == fixed_effect_slope(
        data.sample(frac=1, random_state=1),
        "y",
        "x",
        ["service_date", "stop_id", "window"],
        min_group_n=3,
        min_rows=6,
        bootstrap_replicates=128,
        seed=941,
    )
    constant = data.assign(x=1.0)
    flat = fixed_effect_slope(
        constant,
        "y",
        "x",
        ["service_date", "stop_id"],
        min_group_n=3,
        min_rows=6,
        bootstrap_replicates=128,
        seed=941,
    )
    assert flat["beta"] is None and flat["ci_low"] is None
    assert flat["status"] == "no_within_variation"


def test_headways_use_previous_other_vehicle_in_each_scope_and_day():
    data = pd.DataFrame(
        [
            ("a0", "A", "0", "v1", 0),
            ("a-return", "A", "0", "v1", 5),
            ("b0", "B", "0", "v2", 10),
            ("a1", "A", "0", "v3", 20),
            ("a2", "A", "1", "v4", 25),
            ("c0", "C", "0", "v3", 30),
        ],
        columns=["trip_id", "route_id", "direction_id", "vehicle_id", "arr_ts"],
    ).assign(service_date="d1", stop_id="s", stop_sequence=1)
    data = pd.concat(
        [data, data.iloc[[3]].assign(service_date="d2")], ignore_index=True
    )
    result = actual_headways(data.sample(frac=1, random_state=2))
    a = result.loc[result.trip_id.eq("a1") & result.service_date.eq("d1")].set_index(
        "scope"
    )
    assert a.loc["route", "headway_s"] == 15
    assert a.loc["stop", "headway_s"] == 10
    assert a.loc["other_route", "headway_s"] == 10
    c = result.loc[result.trip_id.eq("c0")].set_index("scope")
    assert c.loc["stop", "prev_trip_id"] == "a2"
    assert c.loc["other_route", "headway_s"] == 5
    assert result.loc[result.service_date.eq("d2"), "headway_s"].isna().all()
    assert result.loc[result.trip_id.eq("a-return"), "headway_s"].isna().all()
    with pytest.raises(ValueError, match="duplikat"):
        actual_headways(pd.concat([data, data.iloc[[0]]], ignore_index=True))


def test_bootstrap_does_not_hide_resamples_without_identifying_variation():
    data = pd.DataFrame(
        {
            "service_date": ["d1"] * 3 + ["d2"] * 3,
            "x": [0, 1, 2, 1, 1, 1],
            "y": [0, 2, 4, 8, 8, 8],
        }
    )
    result = fixed_effect_slope(
        data,
        "y",
        "x",
        ["service_date"],
        min_group_n=3,
        min_rows=3,
        bootstrap_replicates=128,
        seed=941,
    )
    assert result["beta"] == pytest.approx(2)
    assert 0 < result["bootstrap_valid"] < 128
    assert result["ci_low"] is None and result["ci_high"] is None
    assert result["status"] == "undefined_bootstrap"


def test_error_segments_follow_gtfs_adjacency_and_do_not_bridge_unseen_bus():
    rows = []
    delays = {"a": [0, 10, 20], "b": [30, 50, 70], "c": [90, 100, 110]}
    for trip, start in [("a", 0), ("b", 600), ("c", 1200)]:
        for order, (seq, stop) in enumerate([(1, "x"), (3, "y"), (7, "z")]):
            rows.append(
                {
                    "service_date": "d1",
                    "trip_id": trip,
                    "route_id": "A",
                    "direction_id": "0",
                    "stop_id": stop,
                    "stop_sequence": seq,
                    "arr_s": start + 100 * order,
                    "arr_ts": start + 100 * order + delays[trip][order],
                }
            )
    data = pd.DataFrame(rows)
    plan = data.drop(columns="arr_ts")
    observed = data[["service_date", "trip_id", "stop_sequence", "arr_ts"]]
    result = headway_error_segments(
        plan, observed, min_s=180, max_s=3600, error_clip_s=900, window_s=7200
    )
    assert len(result) == 4
    assert result.loc[result.trip_id.eq("b"), "e"].tolist() == [30, 40]
    assert result.loc[result.trip_id.eq("b"), "de"].tolist() == [10, 10]
    assert result.loc[result.trip_id.eq("c"), "de"].tolist() == [-10, -10]
    vehicles = observed.assign(vehicle_id=observed.trip_id.map({"a": "v1", "b": "v1", "c": "v2"}))
    independent = headway_error_segments(plan, vehicles, min_s=180, max_s=3600, error_clip_s=900, window_s=7200)
    assert independent.trip_id.tolist() == ["c", "c"]
    assert headway_error_segments(
        plan,
        observed.loc[~observed.trip_id.eq("b")],
        min_s=180,
        max_s=3600,
        error_clip_s=900,
        window_s=7200,
    ).empty
    with pytest.raises(ValueError):
        fixed_effect_slope(
            pd.DataFrame({"service_date": ["d"], "x": [np.inf], "y": [1]}),
            "y",
            "x",
            ["service_date"],
            min_group_n=1,
            min_rows=1,
            bootstrap_replicates=0,
            seed=1,
        )


def test_interaction_cohort_excludes_validation_lines_before_predecessor_selection():
    rows = []
    for trip, route, start in [("a", "A", 0), ("b", "B", 10), ("c", "A", 20)]:
        for seq in [1, 2, 3]:
            rows.append({"service_date": "d1", "trip_id": trip, "stop_sequence": seq,
                         "route_id": route, "direction_id": "0", "vehicle_id": trip,
                         "stop_id": str(seq), "arr_ts": start + 100 * seq,
                         "dep_ts": start + 100 * seq + 10, "arr_s": start + 100 * seq,
                         "is_first": seq == 1, "is_last": seq == 3})
    data = pd.DataFrame(rows)
    settings = {"excluded_routes": ["194"], "window_s": 7200, "min_group_n": 1,
                "min_rows": 1, "bootstrap_replicates": 32, "bootstrap_seed": 941,
                "schedule_min_s": 5, "schedule_max_s": 3600, "error_clip_s": 900,
                "dwell_max_s": 900, "headway_max_s": 3600, "short_headway_s": 120,
                "blocking_gap_s": 30, "control_gap_min_s": 120, "control_gap_max_s": 600}
    base = interaction_analysis(data, data.drop(columns=["arr_ts", "dep_ts"]), settings, ["A", "B"])
    foreign = data.loc[data.trip_id.eq("b")].assign(trip_id="validation", vehicle_id="v194", route_id="194", arr_ts=lambda d: d.arr_ts + 5, dep_ts=lambda d: d.dep_ts + 50)
    combined = pd.concat([data, foreign], ignore_index=True)
    changed = interaction_analysis(combined, combined.drop(columns=["arr_ts", "dep_ts"]), settings, ["A", "B"])
    for key in ["regressions", "headways", "segments"]:
        pd.testing.assert_frame_equal(base[key], changed[key])
    with pytest.raises(ValueError, match="walidacyj"):
        interaction_analysis(combined, combined.drop(columns=["arr_ts", "dep_ts"]), settings, ["194"])
