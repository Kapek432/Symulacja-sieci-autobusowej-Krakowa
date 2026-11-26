"""Sprawdza kolejność uśredniania i kompletność sparowanych przyjazdów."""

import pandas as pd
import pytest

from krakbus.validation.final_metrics import score_arrivals


def test_scores_distinguish_mean_trajectory_from_replications():
    obs = pd.DataFrame(
        {
            "service_date": ["2026-10-05"],
            "trip_id": ["a"],
            "stop_sequence": [1],
            "route_id": ["179"],
            "arr_delay_s": [20.0],
        }
    )
    pred = pd.concat(
        [
            obs.assign(replication=1, arr_delay_s=10.0),
            obs.assign(replication=2, arr_delay_s=30.0),
        ],
        ignore_index=True,
    )
    mean, runs = score_arrivals(obs, pred, [1, 2])
    assert mean.rmse_s.tolist() == [0]
    assert runs.rmse_s.tolist() == [10, 10]
    with pytest.raises(ValueError, match="niekompletne"):
        score_arrivals(obs, pred.assign(trip_id=["a", "b"]), [1, 2])
