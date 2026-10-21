"""Timetable interventions must change complete trips without mutating sources."""

from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from tests.sim.conftest import DATE, TZ, make_schedule


def frequency_net():
    trips = []
    for direction in (0, 1):
        for i in range(10):
            start = 360 + i * 20 + direction * 10
            end = start + 5
            a, b = ("a", "b") if direction == 0 else ("b", "a")
            fmt = lambda m: f"{m // 60:02}:{m % 60:02}"
            trips.append(
                (
                    f"T{direction}-{i}",
                    "A",
                    str(direction),
                    f"b{direction}-{i}",
                    [(a, fmt(start)), (b, fmt(end))],
                )
            )
    return build_network(index_schedule(make_schedule(trips)), DATE, TZ)


def test_thin_preserves_endpoints_and_other_patterns():
    from krakbus.scenarios.frequency import change_timetable
    from krakbus.scenarios.protocol import FrequencyChange

    net = frequency_net()
    result, lineage = change_timetable(net, FrequencyChange(("A",), "thin"))
    assert set(net.trips.index) - set(result.trips.index) == {
        "T0-4",
        "T0-8",
        "T1-4",
        "T1-8",
    }
    assert len(lineage.query("action == 'removed'")) == 4
    assert len(net.trips) == 20


def test_insert_shifts_all_stops_both_directions():
    from krakbus.scenarios.frequency import change_timetable
    from krakbus.scenarios.protocol import FrequencyChange

    net = frequency_net()
    target, lineage = change_timetable(net, FrequencyChange(("A",), "insert"))
    new = lineage.query("action == 'inserted'")
    assert len(new) == 4
    assert set(new.source_trip_id) == {"T0-3", "T0-7", "T1-3", "T1-7"}
    assert set(new.shift_s) == {600.0}
    for row in new.itertuples():
        orig = net.stop_times.query("trip_id == @row.source_trip_id")
        added = target.stop_times.query("trip_id == @row.trip_id")
        np.testing.assert_array_equal(
            added.arr_s.to_numpy(), orig.arr_s.to_numpy() + 600
        )
        assert added.stop_id.tolist() == orig.stop_id.tolist()
    again, _ = change_timetable(net, FrequencyChange(("A",), "insert"))
    pd.testing.assert_frame_equal(target.trips, again.trips)


def test_stable_ids_and_collision():
    from krakbus.scenarios.frequency import change_timetable
    from krakbus.scenarios.protocol import FrequencyChange

    net = frequency_net()
    _target, lineage = change_timetable(net, FrequencyChange(("A",), "insert"))
    tid = lineage.query("action == 'inserted'").iloc[0].trip_id
    bad = replace(net, trips=net.trips.rename(index={"T0-9": tid}))
    with pytest.raises(ValueError, match="koliz"):
        change_timetable(bad, FrequencyChange(("A",), "insert"))


def test_no_mutation_and_valid_offsets():
    from krakbus.scenarios.frequency import change_timetable, variant_plan
    from krakbus.scenarios.protocol import FrequencyChange

    net = frequency_net()
    before = net.stop_times.copy(deep=True)
    target, _ = change_timetable(net, FrequencyChange(("A",), "insert"))
    pd.testing.assert_frame_equal(net.stop_times, before)
    for tid, trip in target.trips.iterrows():
        rows = target.stop_times.iloc[
            int(trip.row_start) : int(trip.row_start + trip.n_rows)
        ]
        assert set(rows.trip_id) == {tid}
    plan = variant_plan(target)
    assert {"next_sequence", "to_stop", "prev_trip", "layover_in_s"} <= set(plan)
    assert len(plan) == 48
