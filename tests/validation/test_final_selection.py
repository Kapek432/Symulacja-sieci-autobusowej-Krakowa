"""Sprawdza wspólną próbę zdarzeń w strumieniu i równą wagę dób SELECT."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest


def _runner():
    path = (
        Path(__file__).resolve().parents[2] / "tools/calibration/run_final_selection.py"
    )
    spec = importlib.util.spec_from_file_location("final_selection", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_stream_aligns_keys_and_scores_mean_before_nonlinear_error():
    runner = _runner()
    arrivals = pd.DataFrame(
        {
            "service_date": ["2026-10-26"] * 2,
            "trip_id": ["a", "b"],
            "stop_sequence": [1, 1],
            "route_id": ["179"] * 2,
            "arr_delay_s": [20, 50],
        }
    )
    a = arrivals.assign(arr_delay_s=[10, 40])
    b = arrivals.assign(arr_delay_s=[30, 60]).iloc[::-1]
    mean, replicas = runner.score_stream(arrivals, iter([a, b]), [1, 2])
    assert mean.rmse_s.tolist() == [0]
    assert replicas.rmse_s.tolist() == [10, 10]
    with pytest.raises(ValueError, match="niekompletna"):
        runner.score_stream(arrivals, iter([a, b.iloc[:1]]), [1, 2])


def test_ranking_aggregates_events_within_day_then_weights_days_equally():
    runner = _runner()
    scores = pd.DataFrame(
        {
            "variant": ["m3"] * 3,
            "service_date": ["1", "1", "2"],
            "n": [1, 3, 100],
            "rmse_s": [0, 20, 0],
            "mae_s": [0, 20, 0],
        }
    )
    result = runner.ranking(scores).iloc[0]
    assert result.mean_daily_rmse_s == pytest.approx((300**0.5) / 2)
    assert result.mean_daily_mae_s == 7.5
    assert result.n_arrivals == 104
