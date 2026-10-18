import numpy as np
import pandas as pd
import pytest

from krakbus.calib.loo_metrics import compare_events, headway_pairs


def fixture():
    rows = []
    for trip in range(4):
        for pos, seq in enumerate([10, 20, 40, 80, 160]):
            rows.append(
                {
                    "service_date": "2026-10-05",
                    "trip_id": str(trip),
                    "route_id": "X",
                    "direction_id": "0",
                    "block_key": str(trip),
                    "stop_sequence": seq,
                    "stop_id": str(pos),
                    "arr_s": trip * 600 + pos * 60,
                    "position": pos / 4,
                    "arr_delay_s": trip * pos * 10.0,
                    "vehicle_id": str(trip),
                }
            )
    frame = pd.DataFrame(rows)
    return frame.drop(columns=["arr_delay_s", "vehicle_id"]), frame


def test_loo_metrics_zero_error_known_headway_growth_and_no_missing_bus_bridge():
    plan, obs = fixture()
    sim = obs.assign(replication=1)
    metrics, bins, hourly, pairs = compare_events(
        plan, obs, sim, min_n=2, position_bins=5, headway_min_s=180, headway_max_s=3600
    )
    assert metrics.iloc[0].rmse_s == 0
    assert metrics.iloc[0].ks_d == 0
    assert pairs.groupby("stop_id").error_s.mean().tolist() == [
        0.0,
        10.0,
        20.0,
        30.0,
        40.0,
    ]
    missing = obs.loc[~((obs.trip_id == "1") & (obs.stop_sequence == 40))]
    supported = headway_pairs(plan, missing, min_headway_s=180, max_headway_s=3600)
    assert not ((supported.trip_id == "2") & (supported.stop_sequence == 40)).any()
    assert bins.loc[bins.source == "observed", "n"].sum() == len(pairs)
    assert not hourly.empty


def test_loo_missing_prediction_rejected_without_dropping_observation():
    plan, obs = fixture()
    with pytest.raises(ValueError, match="predykcj"):
        compare_events(plan, obs, obs.iloc[1:].assign(replication=1), min_n=2)


def test_sigma_slope_uses_headway_errors_not_arrival_delay_spread():
    plan, obs = fixture()
    # Pair headway errors = [0, +pos*10, -pos*10], SD = pos*10.
    obs["arr_delay_s"] = (
        obs.trip_id.map({"0": 0, "1": 0, "2": 1, "3": 0}) * obs.position * 40
    )
    _, bins, _, _ = compare_events(
        plan, obs, obs.assign(replication=1), min_n=2, position_bins=5
    )
    assert np.allclose(
        bins.loc[bins.source == "observed", "sigma_e_s"], [0, 10, 20, 30, 40]
    )
    assert np.isfinite(bins.sigma_e_s).all()
