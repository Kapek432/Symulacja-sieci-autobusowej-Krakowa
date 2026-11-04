import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.bunching_metrics import measure_bunching, summarize_bunching


def test_zero_gaps_count_and_same_vehicle_pairs_excluded():
    cohort = pd.DataFrame(
        {
            "group": [0] * 5,
            "trip_id": list("abcde"),
            "block_key": ["x", "y", "y", "z", "w"],
            "arr_s": [100, 200, 300, 400, 500],
            "h0_s": [100] * 5,
        }
    )
    cfg = {"window_s": [0, 600], "bunching_fraction": 0.25}
    values, groups = measure_bunching(cohort, np.array([100, 100, 101, 300, 400]), cfg)
    assert values["n_pairs"] == 3
    assert values["close_fraction"] == 1 / 3
    assert values["first_found"] == 1
    assert values["restricted_first_s"] == 100
    assert groups.n_close.sum() == 1
    values, _ = measure_bunching(cohort, np.arange(5) * 100 + 100, cfg)
    assert values["first_found"] == 0
    assert values["restricted_first_s"] == 600
    assert values["cv_h"] == 0


def test_bootstrap_whole_replicates_preserves_constant_paired_difference():
    cfg = {
        "gammas": [0.0, 0.1],
        "scopes": ["route", "stop"],
        "bootstrap_seed": 3521,
        "bootstrap_resamples": 100,
        "confidence": 0.95,
    }
    identity = {"settings": cfg, "days": ["a", "b", "c"], "replications_used": 30}
    rows = []
    for day in identity["days"]:
        for rep in range(30):
            for panel in ["dense", "corridor"]:
                for scope in cfg["scopes"]:
                    for g in cfg["gammas"]:
                        rows.append(
                            {
                                "service_date": day,
                                "replication": rep,
                                "panel": panel,
                                "scope": scope,
                                "gamma": g,
                                "cv_h": rep + 20 * g,
                                "close_fraction": 0.1,
                                "mean_headway_s": 100,
                                "first_found": 1,
                                "restricted_first_s": 50,
                                "outside_window_fraction": 0,
                                "rejected": 0,
                            }
                        )
    samples = pd.DataFrame(rows)
    paired = summarize_bunching(samples, identity)["paired"]
    np.testing.assert_allclose(
        paired.loc[paired.metric.eq("cv_h"), ["effect", "ci_low", "ci_high"]], 2
    )
    with pytest.raises(ValueError, match="niekompletna|nieskończone"):
        summarize_bunching(samples.iloc[1:], identity)
    with pytest.raises(ValueError, match="duplikaty"):
        summarize_bunching(pd.concat([samples, samples.iloc[:1]]), identity)
    invalid = samples.copy()
    mask = (
        invalid.gamma.eq(0.1) & invalid.replication.eq(1) & invalid.service_date.eq("a")
    )
    invalid.loc[mask, "rejected"] = 1
    invalid.loc[
        mask,
        [
            "cv_h",
            "close_fraction",
            "mean_headway_s",
            "first_found",
            "restricted_first_s",
            "outside_window_fraction",
        ],
    ] = np.nan
    invalid_result = summarize_bunching(invalid, identity)["summary"]
    bad = invalid_result.loc[
        invalid_result.gamma.eq(0.1) & invalid_result.metric.eq("cv_h")
    ]
    assert bad.value.isna().all() and bad.ci_low.isna().all()
    rate = invalid_result.loc[
        invalid_result.gamma.eq(0.1) & invalid_result.metric.eq("rejected")
    ]
    np.testing.assert_allclose(rate.value, 1 / 90)
    smoke = samples.loc[samples.replication.eq(0)]
    result = summarize_bunching(smoke, identity | {"replications_used": 1})
    assert result["summary"].ci_low.isna().all()


def test_vectorized_groups_match_independent_group_reference():
    rng = np.random.default_rng(35)
    frames = []
    clocks = []
    for group in range(4):
        plan = np.arange(12) * (100 + group * 20)
        actual = plan + rng.normal(0, 80, len(plan))
        frames.append(
            pd.DataFrame(
                {
                    "group": group,
                    "trip_id": [f"{group}-{j}" for j in range(12)],
                    "block_key": [f"b{j // 2}" for j in range(12)],
                    "arr_s": plan,
                    "h0_s": 100 + group * 20,
                }
            )
        )
        clocks.extend(actual)
    cohort = pd.concat(frames, ignore_index=True)
    cfg = {"window_s": [-100, 10000], "bunching_fraction": 0.25}
    values, groups = measure_bunching(cohort, np.array(clocks), cfg)
    expected = []
    for group, part in cohort.assign(actual=clocks).groupby("group"):
        part = part.sort_values(["actual", "trip_id"])
        h = np.diff(part.actual)[
            part.block_key.to_numpy()[1:] != part.block_key.to_numpy()[:-1]
        ]
        expected.append(
            {
                "group": group,
                "n_pairs": len(h),
                "cv_h": h.std() / h.mean(),
                "n_close": int((h < part.h0_s.iloc[0] / 4).sum()),
            }
        )
    expected = pd.DataFrame(expected)
    np.testing.assert_allclose(
        groups[["group", "n_pairs", "cv_h", "n_close"]],
        expected[["group", "n_pairs", "cv_h", "n_close"]],
        atol=1e-10,
    )
    assert values["n_pairs"] == expected.n_pairs.sum()


@pytest.mark.parametrize("mode", ["audit", "full"])
def test_report_refuses_audit_or_missing_partitions(tmp_path, mode):
    import json

    from krakbus.scenarios.bunching_report import report_bunching

    identity = {
        "mode": mode,
        "code": {},
        "days": ["2026-10-06"],
        "replications_used": 30,
    }
    (tmp_path / "run.json").write_text(json.dumps({"identity": identity}))
    with pytest.raises(ValueError, match="raport wymaga|brak kompletnych"):
        report_bunching(tmp_path)
