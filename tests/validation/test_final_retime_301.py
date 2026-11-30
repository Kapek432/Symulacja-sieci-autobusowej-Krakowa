from types import SimpleNamespace

import numpy as np
import pandas as pd

from krakbus.sim.network import Network
from tools.calibration.run_final_retime_301 import (
    WINDOW_S,
    _departures,
    _plan_shifts,
    _retime,
    _wait_metrics,
)


def _network(next_minute):
    start = WINDOW_S[0]
    ids = ["parent", "adjustable", "successor", "earlier", "later"]
    trips = pd.DataFrame(
        {
            "block_key": ["a", "a", "a", "b", "c"],
            "route_id": ["999", "301", "888", "301", "301"],
            "direction_id": ["0"] * 5,
            "prev_trip": [None, "parent", "adjustable", None, None],
            "start_s": start
            + 60 * np.array([-10, 10, next_minute, 0, 40], dtype=float),
            "end_s": start
            + 60 * np.array([0, 20, next_minute + 10, 10, 50], dtype=float),
            "layover_in_s": [np.nan, 600, 60 * (next_minute - 20), np.nan, np.nan],
            "row_start": np.arange(0, 10, 2),
            "n_rows": [2] * 5,
        },
        index=ids,
    )
    times = np.column_stack([trips.start_s, trips.end_s]).ravel()
    stops = pd.DataFrame(
        {
            "trip_id": np.repeat(ids, 2),
            "stop_id": ["a", "p", "p", "k", "k", "b", "p", "k", "p", "k"],
            "arr_s": times,
            "dep_s": times,
            "t_s": np.tile([600, 0], 5),
        }
    )
    return Network("2026-11-09", 0, trips, stops, pd.DataFrame())


MODEL = SimpleNamespace(
    routes={}, loop=SimpleNamespace(l_min_s=72.5), not_before_schedule=True
)


def test_retime_preserves_cycle_endpoints_and_reduces_only_available_slack():
    base = _network(next_minute=30)
    shifts, candidates = _plan_shifts(base, MODEL, _departures(base), 300)
    result = _retime(base, shifts, MODEL)
    assert candidates == 1
    np.testing.assert_array_equal(shifts, [0, 300, 0, 0, 0])
    assert result.trips.loc["successor", "layover_in_s"] == 300
    assert result.trips.loc["adjustable", "layover_in_s"] == 900
    pd.testing.assert_series_equal(base.stop_times.t_s, result.stop_times.t_s)
    for column, aggregate in (("start_s", "min"), ("end_s", "max")):
        pd.testing.assert_series_equal(
            base.trips.groupby("block_key")[column].agg(aggregate),
            result.trips.groupby("block_key")[column].agg(aggregate),
        )


def test_retime_keeps_original_short_layover():
    base = _network(next_minute=23)
    shifts, _ = _plan_shifts(base, MODEL, _departures(base), 300)
    assert not shifts.any()


def test_wait_uses_both_edges_of_fixed_window():
    left, right = WINDOW_S
    times = np.arange(left - 1800, right + 1801, 3600)
    assert _wait_metrics(times) == {
        "wait_s": 1800.0,
        "gap_p90_s": 3600.0,
        "gap_max_s": 3600.0,
    }
