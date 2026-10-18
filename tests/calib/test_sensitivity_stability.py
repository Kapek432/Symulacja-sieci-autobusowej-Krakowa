import numpy as np
import pandas as pd
import pytest

from krakbus.calib.sensitivity_stability import compare_reports, rank_metrics
from krakbus.calib.snapshot import create_snapshot, verify_snapshot


def test_rank_metrics_use_average_ties_and_report_undefined_constant_ranks():
    a = pd.Series([3.0, 2.0, 1.0], index=["a", "b", "c"])
    rows, result = rank_metrics(a, a, 2)
    assert result["spearman"] == pytest.approx(1.0)
    assert result["top_k_overlap"] == 2
    _, reversed_result = rank_metrics(a, a.iloc[::-1].set_axis(a.index), 2)
    assert reversed_result["spearman"] == pytest.approx(-1.0)
    assert reversed_result["top_k_overlap"] == 1
    ties = pd.Series([1.0, 1.0, 0.0], index=["b", "a", "c"])
    rows, result = rank_metrics(ties, ties, 1)
    assert rows.set_index("parameter").loc["a", "rank_first"] == 1.5
    assert result["top_first"] == ["a"]
    _, constant = rank_metrics(a * 0, a * 0, 2)
    assert constant["spearman"] is None
    with pytest.raises(ValueError):
        rank_metrics(a, pd.Series([np.nan, 2, 1], index=a.index), 2)


def make_report(tmp_path, name, seeds, effects, *, change=None):
    features = pd.DataFrame(
        {
            "feature": ["x/a", "x/b"],
            "value": [0.0, 0.0],
            "scale": [1.0, 1.0],
            "weight": [0.5, 0.5],
            "family": ["x", "x"],
        }
    )
    design = pd.DataFrame(
        {
            "a": [0.0, 0.0, 2 / 3, 1.0, 1 / 3, 1 / 3],
            "b": [0.0, 2 / 3, 2 / 3, 1.0, 1.0, 1 / 3],
        }
    )
    metadata = {
        "scope": "local",
        "center": {"a": 0.5, "b": 0.5},
        "bounds": {"a": {"low": 0.4, "high": 0.6}, "b": {"low": 0.4, "high": 0.6}},
        "global_bounds": {
            "a": {"low": 0.0, "high": 1.0},
            "b": {"low": 0.0, "high": 1.0},
        },
        "fit_contract": {"same": True},
        "fit_prepared_sha256": "same",
        "fit_best_sha256": "same",
        "options": {"trajectories": 2, "levels": 4},
        "seeds": seeds,
        "versions": {"numpy": "same"},
        "code": {"src/krakbus/sim/model.py": "same"},
        "report": {
            "status": "screening_complete",
            "scope": "local",
            "partition": "calib",
            "days": ["day"],
            "invalid_points": [],
            "parameters": 2,
            "points": 6,
        },
    }
    indices = pd.DataFrame(
        [
            {
                "parameter": p,
                "output": output,
                "mu": value,
                "mu_star": value,
                "sigma": 0.2,
                "mu_star_conf": 0.1,
            }
            for p, value in zip(["a", "b"], effects)
            for output in ["distance", "family/x", "feature/x/a", "feature/x/b"]
        ]
    )
    tables = {
        "design.parquet": design,
        "physical.parquet": 0.4 + design * 0.2,
        "inputs/objective.parquet": features,
        "indices.parquet": indices,
    }
    if change:
        change(metadata, tables)
    return create_snapshot(tmp_path, name, metadata, tables, {})


def test_comparison_is_immutable_and_rejects_mismatched_design_or_incomplete_report(
    tmp_path,
):
    a = make_report(tmp_path, "a", [1, 2, 3], [2.0, 1.0])
    b = make_report(tmp_path, "b", [4, 5, 6], [1.0, 2.0])
    out = tmp_path / "comparison"
    compare_reports(a, b, out, 1)
    report = verify_snapshot(out)["metadata"]["report"]
    assert report["metrics"]["distance"]["spearman"] == pytest.approx(-1.0)
    assert report["metrics"]["features"]["top_k_overlap"] == 0
    assert not report["freeze_performed"]
    assert (out / "rank-stability.png").exists()
    with pytest.raises(ValueError, match="niezmienny"):
        compare_reports(a, b, out, 1)

    def changed_design(meta, tables):
        tables["physical.parquet"] = tables["physical.parquet"] + 0.01

    bad = make_report(tmp_path, "bad", [4, 5, 6], [1.0, 2.0], change=changed_design)
    with pytest.raises(ValueError, match="physical"):
        compare_reports(a, bad, tmp_path / "bad-out", 1)

    def incomplete(meta, tables):
        meta["report"]["status"] = "incomplete_features"

    bad = make_report(tmp_path, "incomplete", [4, 5, 6], [1.0, 2.0], change=incomplete)
    with pytest.raises(ValueError, match="kompletn"):
        compare_reports(a, bad, tmp_path / "incomplete-out", 1)

    def changed_core(meta, tables):
        meta["code"]["src/krakbus/sim/model.py"] = "changed"

    bad = make_report(tmp_path, "runtime", [4, 5, 6], [1.0, 2.0], change=changed_core)
    with pytest.raises(ValueError, match="runtime"):
        compare_reports(a, bad, tmp_path / "runtime-out", 1)


def test_comparison_rejects_overlapping_seeds_changed_weights_and_missing_indices(
    tmp_path,
):
    first = make_report(tmp_path, "first", [1, 2, 3], [2.0, 1.0])
    overlap = make_report(tmp_path, "overlap", [3, 4, 5], [1.0, 2.0])
    with pytest.raises(ValueError, match="rozłączne"):
        compare_reports(first, overlap, tmp_path / "overlap-out", 1)

    def changed_weights(meta, tables):
        tables["inputs/objective.parquet"].loc[0, "weight"] = 0.6

    weighted = make_report(
        tmp_path, "weights", [4, 5, 6], [1.0, 2.0], change=changed_weights
    )
    with pytest.raises(ValueError, match="objective"):
        compare_reports(first, weighted, tmp_path / "weights-out", 1)

    def missing_index(meta, tables):
        tables["indices.parquet"] = tables["indices.parquet"].iloc[1:]

    missing = make_report(
        tmp_path, "missing", [4, 5, 6], [1.0, 2.0], change=missing_index
    )
    with pytest.raises(ValueError, match="indeksy"):
        compare_reports(first, missing, tmp_path / "missing-out", 1)
