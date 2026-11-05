"""Reguły dodawania pełnych kursów oraz jawny koszt alternatywy."""

import pandas as pd
import pytest

from krakbus.scenarios.new_line_budget import (
    added_resource_hours,
    build_strengthening,
    match_budget,
)
from tests.scenarios.test_frequency import frequency_net


def design():
    return {
        "settings": {
            "window_s": [21600, 40000],
            "strengthening_every": [None, 1, 2, 3, 4, 6, 8, 12],
            "budget_tolerance": 0.05,
        },
        "donor_routes": ["A"],
    }


def test_every_one_two_directions_first_gap_zero():
    n = frequency_net()
    _t, l = build_strengthening(n, {"A": 2}, design())
    added = l.query("action == 'inserted'")
    assert len(added) == 10
    assert set(added.source_trip_id) == {
        f"T{d}-{i}" for d in (0, 1) for i in (0, 2, 4, 6, 8)
    }


def test_no_insertion_across_pattern_change():
    n = frequency_net()
    n.stop_times.loc[n.stop_times.trip_id.eq("T0-1"), "stop_id"] = "z"
    _, l = build_strengthening(n, {"A": 1}, design())
    assert "T0-0" not in set(l.query("action == 'inserted'").source_trip_id)
    assert "T0-1" not in set(l.query("action == 'inserted'").source_trip_id)


def test_lexicographic_budget_tie():
    n = frequency_net()
    d = design()
    d["settings"]["strengthening_every"] = [None, 1, 2]
    t, _l, r = match_budget(n, 0, d, 360)
    assert r["every"] == {"A": None}
    assert r["occupied_hours"] == 0
    pd.testing.assert_frame_equal(t.trips, n.trips)


def test_mismatch_over_five_percent_is_reported():
    n = frequency_net()
    t, l, r = match_budget(n, 1000, design(), 360)
    assert r["budget_matched"] is False
    assert r["relative_mismatch"] > 0.05
    assert added_resource_hours(
        t, tuple(l.query("action == 'inserted'").trip_id)
    ) == pytest.approx(r["occupied_hours"])
