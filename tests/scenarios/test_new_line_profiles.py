"""Kontrakty profili nowej linii, niezależne od lokalnych danych."""

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.new_line_profiles import (
    build_donor_profiles,
    load_new_line_design,
    lookup_profile,
)
from krakbus.sim.network import Network


def donor_net(day, durations, starts=None):
    starts = starts or [25200] * len(durations)
    trips, rows = [], []
    for i, (duration, start) in enumerate(zip(durations, starts, strict=True)):
        tid = f"t{i}"
        trips.append({"trip_id": tid, "route_id": "139", "direction_id": "0"})
        for j, stop in enumerate(["a", "b"]):
            rows.append(
                {
                    "trip_id": tid,
                    "stop_sequence": j,
                    "stop_id": stop,
                    "arr_s": start if j == 0 else start + duration,
                    "dep_s": start if j == 0 else start + duration,
                    "t_s": duration if j == 0 else 0,
                    "seg_id": 0 if j == 0 else -1,
                }
            )
    return Network(
        day,
        0,
        pd.DataFrame(trips).set_index("trip_id"),
        pd.DataFrame(rows),
        pd.DataFrame([{"from_stop": "a", "to_stop": "b"}]),
    )


PIECES = {"west": {"donor": "139", "stops": ["a", "b"]}}


def test_daily_medians_have_equal_weight():
    p = build_donor_profiles(
        {"d1": donor_net("d1", [10] * 10), "d2": donor_net("d2", [30])}, PIECES
    )
    assert lookup_profile(p, "139", "a", "b", 25200) == (20, 0, "observed_bin")


def test_only_adjacent_planned_edges():
    n = donor_net("d", [10])
    n.stop_times.loc[1, "stop_id"] = "c"
    with pytest.raises(ValueError, match="brak"):
        build_donor_profiles({"d": n}, PIECES)


def test_missing_bin_uses_same_edge_median():
    p = build_donor_profiles({"d": donor_net("d", [10, 30], [25200, 39600])}, PIECES)
    assert lookup_profile(p, "139", "a", "b", 32400) == (20, 0, "edge_median")


def test_absent_edge_or_nonfinite_times_rejected():
    with pytest.raises(ValueError):
        build_donor_profiles({"d": donor_net("d", [np.nan])}, PIECES)
    p = build_donor_profiles({"d": donor_net("d", [10])}, PIECES)
    with pytest.raises(ValueError, match="brak"):
        lookup_profile(p, "139", "b", "c", 25200)


def test_after_window_uses_flagged_edge_bin():
    p = build_donor_profiles({"d": donor_net("d", [10, 30], [25200, 39600])}, PIECES)
    assert lookup_profile(p, "139", "a", "b", 70000) == (30, 0, "clamped_bin")


def test_design_has_two_21_stop_directions():
    d = load_new_line_design(Path("docs/experiments/M5_S6_PROTOKOL.yaml"))
    assert d["route_id"] == "S6-AGH-ARENA"
    assert (
        len(d["directions"]["0"]["stops"]) == len(d["directions"]["1"]["stops"]) == 21
    )
    assert (
        d["directions"]["0"]["stops"][0] == d["directions"]["1"]["stops"][-1] == "7423"
    )
