"""Przenoszenie GPS wymaga prawdziwych końców kursów i jawnego wsparcia."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def runner():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/run_final_propagation.py"
    )
    spec = importlib.util.spec_from_file_location("propagation", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def example():
    plan = pd.DataFrame(
        {
            "service_date": ["d"] * 8,
            "trip_id": np.repeat(["a", "b", "c", "d"], 2),
            "stop_sequence": [1, 2] * 4,
            "route_id": np.repeat(["704", "179", "179", "144"], 2),
            "arr_s": [0, 100, 400, 500, 1100, 1200, 2100, 2200],
            "dep_s": [0, 100, 400, 500, 1100, 1200, 2100, 2200],
            "prev_trip": [None, None, "a", "a", "b", "b", "c", "c"],
            "layover_in_s": [np.nan, np.nan, 300, 300, 600, 600, 900, 900],
        }
    )
    obs = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=[np.nan, 600, np.nan, 500, np.nan, 600, np.nan, 0],
        dep_delay_s=[0, 600, 120, 500, 119, 600, 120, 0],
        vehicle_id=["V1", "V1", "V1", "V1", "V2", "V2", "", ""],
    )
    chains = pd.DataFrame(
        {
            "service_date": ["d"],
            "vehicle_id": ["V1"],
            "trip_id": ["a"],
            "next_trip_id": ["b"],
            "follows_block": [True],
        }
    )
    return plan, obs, chains


def test_true_endpoints_vehicle_and_observed_order_are_separate():
    tool = runner()
    links = tool.matched_links(*example()).set_index("trip_id")
    assert links.vehicle_status.to_dict() == {
        "b": "same",
        "c": "different",
        "d": "missing",
    }
    assert links.loc["b", "observed_consecutive"]
    assert links.loc["b", "end_delay_s"] == 600
    plan, obs, chains = example()
    chains["next_trip_id"] = "other"
    assert not tool.matched_links(plan, obs, chains).observed_consecutive.any()
    plan.loc[plan.trip_id.eq("b"), "prev_trip"] = "unobserved"
    assert "b" not in tool.matched_links(plan, obs, chains).trip_id.tolist()


def test_blank_vehicle_is_not_confirmed_identity():
    tool = runner()
    plan, obs, chains = example()
    obs.loc[obs.trip_id.isin(["a", "b"]), "vehicle_id"] = " "
    result = tool.matched_links(plan, obs, chains).set_index("trip_id")
    assert result.loc["b", "vehicle_status"] == "missing"


def test_bins_keep_threshold_120s_and_exclude_704_on_either_side():
    tool = runner()
    links = tool.matched_links(*example())
    counts = tool.binned_counts(links)
    selected = counts.loc[counts.mode_name.eq("same_vehicle") & counts.scope.eq("all")]
    assert selected.n_pairs.sum() == 1
    assert selected.n_delayed.sum() == 1
    cell = selected.loc[
        selected.reserve_bin_min.eq("5-<10") & selected.end_delay_bin_min.eq("10+")
    ]
    assert cell.n_pairs.iloc[0] == 1
    assert (
        counts.loc[
            counts.mode_name.eq("same_vehicle") & counts.scope.eq("without_704"),
            "n_pairs",
        ].sum()
        == 0
    )


def test_bootstrap_never_turns_empty_resample_into_zero_probability():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/reports/publish_final_propagation.py"
    )
    spec = importlib.util.spec_from_file_location("publish_propagation", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    result = tool.cluster_rate(np.array([0, 100]), np.array([0, 50]))
    assert result["percent"] == 50
    assert result["bootstrap_empty"] > 0
    assert np.isnan(result["ci95_low_pct"])
    result = tool.cluster_rate(np.array([2, 2]), np.array([1, 1]))
    assert result["ci95_low_pct"] == pytest.approx(50)
    assert result["ci95_high_pct"] == pytest.approx(50)


def test_publication_rejects_missing_day_and_checks_all_outputs(tmp_path, monkeypatch):
    import json

    from krakbus.calib.snapshot import sha256
    from krakbus.validation.artifacts import write_partition

    path = (
        Path(__file__).resolve().parents[2]
        / "tools/reports/publish_final_propagation.py"
    )
    spec = importlib.util.spec_from_file_location("publish_propagation", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    (tmp_path / "docs/results").mkdir(parents=True)
    source, ref = tmp_path / "run", tmp_path / "comparison-test"
    source.mkdir()
    ref.mkdir()
    days = {
        f"2026-11-{d:02}": "special_test" if d in [10, 11, 12] else "test"
        for d in [7, 8, 9, 10, 11, 12, 13, 14]
    }
    (ref / "run.json").write_text(json.dumps({"identity": {"days": days}}))
    (source / "run.json").write_text(
        json.dumps(
            {
                "identity": {
                    "days": days,
                    "reference_run_sha256": sha256(ref / "run.json"),
                }
            }
        )
    )
    with pytest.raises(ValueError, match="brak doby"):
        tool.publish(source)
    run = runner()
    links = run.matched_links(*example())
    # Kategorie mają kolejność przedziałów inną niż sortowanie tekstowe.
    categorized = run.binned_counts(links)
    categorized["reserve_bin_min"] = pd.Categorical(
        categorized.reserve_bin_min, categories=run.RESERVES, ordered=True
    )
    categorized["end_delay_bin_min"] = pd.Categorical(
        categorized.end_delay_bin_min, categories=run.DELAYS, ordered=True
    )
    for day, cohort in days.items():
        write_partition(
            source,
            day,
            {
                "counts.parquet": categorized.assign(day=day, cohort=cohort),
                "links.parquet": links,
                "audit.parquet": pd.DataFrame(
                    [
                        {
                            "day": day,
                            "n_good_endpoints": 3,
                            "n_same_vehicle": 1,
                            "n_observed_sequence": 1,
                            "n_different_vehicle": 1,
                            "n_missing_vehicle": 1,
                            "n_nonnegative_links": 3,
                            "n_missing_endpoints": 0,
                        }
                    ]
                ),
            },
        )
    tool.publish(source)
    out = tmp_path / "docs/benchmarks/final-v1"
    proof = json.loads((out / "propagation-test-sources.json").read_text())
    assert all(
        sha256(tmp_path / name) == digest for name, digest in proof["files"].items()
    )
    summary = pd.read_csv(out / "propagation-test-summary.csv")
    selected = summary.loc[
        summary.group.eq("ordinary")
        & summary.mode_name.eq("same_vehicle")
        & summary.scope.eq("all")
    ]
    assert selected.n_pairs.sum() == 5
    assert selected.n_delayed.sum() == 5


def test_chronology_sensitivity_flags_reversed_times_without_changing_primary():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/reports/publish_final_propagation.py"
    )
    spec = importlib.util.spec_from_file_location("publish_propagation", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    links = runner().matched_links(*example())
    original = links.copy(deep=True)
    # Dla b: 300 + 120 - 600 = -180 s, niemożliwa kolejność końców.
    counts, audit = tool.chronology_sensitivity(links)
    assert audit["n_negative_gap_same_vehicle"] == 1
    assert audit["min_actual_gap_s"] == -180
    assert audit["n_chronological_vehicle"] == 0
    assert counts.n_pairs.sum() == 0
    pd.testing.assert_frame_equal(links, original)
