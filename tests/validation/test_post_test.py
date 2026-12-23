"""Sprawdza granice grup, ważenie par oraz propagację dawki bez losowego tła."""

import numpy as np
import pandas as pd

from tools.reports.publish_post_test import _classify, _summary


def test_thresholds_and_layovers():
    frame = pd.DataFrame(
        {
            "reserve_s": [299, 300, 599, 600, 899, 900],
            "end_delay_s": [599, 600, 600, 600, 600, 600],
            "dep_delay_s": [120, 119, 120, 120, 120, 120],
            "minimum": [120, 120, 119, 120, 120, 120],
            "tail": 0.25,
        }
    )
    result = _classify(frame)
    assert list(result.gap) == ["0-<5", "5-<10", "5-<10", "10-<15", "10-<15", "15+"]
    assert list(result.gps_hit) == [False, False, True, True, True, True]
    assert list(result.rule) == [0, 1, 1, 1, 0.25, 0.25]


def test_pairs_weighted_together_and_empty_bootstrap_days():
    daily = pd.DataFrame(
        {
            "n": [10, 20],
            "gps_n": [0, 4],
            "gps_hits": [0, 1],
            "rule_hits": [0, 2],
            "des_n": [1, 9],
            "des_hits": [1, 1],
        }
    )
    row = _summary(daily, np.array([[0, 0], [0, 1], [1, 1]]))
    assert row["des_empty"] == 1
    assert row["des_diff_pp"] == -5
    assert row["rule_diff_pp"] == 25


def test_fixed_shock_without_random_background(monkeypatch):
    from pathlib import Path

    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "tools/calibration")
    )
    from run_post_test import _extra, _impact

    np.testing.assert_equal(
        _extra(np.array([-80.0, 1.0, 60.0]), 120), [39.0, 120.0, 120.0]
    )
    case = ("P1", 120, [(0, -1, 0, 1), (1, 0, 1, 1)], np.array([0]))
    result = _impact(
        case,
        np.zeros(4),
        np.array([60.0, 0.0, 60.0, 0.0]),
        np.array([61140, 61200, 61260, 61320]),
        np.array([0, 2]),
        np.array([1, 3]),
        np.array([np.inf, 60.0]),
    )
    assert result["direct_trips"] == result["downstream_trips"] == 1
    assert result["last_impact_after_end_s"] == 180
