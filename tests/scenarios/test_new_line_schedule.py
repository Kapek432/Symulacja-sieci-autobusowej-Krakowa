"""Nowe kursy nie mogą zmieniać istniejących obiegów ani segmentów."""

import pandas as pd
import pytest

from krakbus.scenarios.new_line_schedule import assign_added_blocks, build_new_line
from tests.scenarios.test_frequency import frequency_net


def inputs():
    net = frequency_net()
    design = {
        "route_id": "S6-AGH-ARENA",
        "settings": {"window_s": [25200, 68400]},
        "directions": {
            "0": {"stops": ["a", "b", "c"], "donors": ["139", "124"]},
            "1": {"stops": ["c", "b", "a"], "donors": ["124", "139"]},
        },
    }
    p = pd.DataFrame(
        [
            {
                "donor": d,
                "from_stop": a,
                "to_stop": b,
                "travel_s": 1800.0,
                "dwell_s": 60.0,
                "bin_start_s": 25200,
                "bin_s": 7200,
            }
            for d, a, b in [
                ("139", "a", "b"),
                ("124", "b", "c"),
                ("124", "c", "b"),
                ("139", "b", "a"),
            ]
        ]
    )
    return net, design, p


def test_900_seconds_produces_96_trips():
    n, d, p = inputs()
    target, lineage = build_new_line(n, p, d, 900)
    assert len(lineage.query("action == 'inserted'")) == 96
    assert len(target.trips) == len(n.trips) + 96


def test_half_open_departures_and_late_arrivals():
    n, d, p = inputs()
    t, _ = build_new_line(n, p, d, 900)
    new = t.trips.query("route_id == 'S6-AGH-ARENA'")
    assert new.start_s.min() == 25200
    assert new.start_s.max() == 67500
    assert new.end_s.max() > 68400


def test_join_dwell_counted_once():
    n, d, p = inputs()
    t, _ = build_new_line(n, p, d, 900)
    tid = t.trips.query("route_id == 'S6-AGH-ARENA'").index[0]
    st = t.stop_times.loc[t.stop_times.trip_id.eq(tid)]
    assert st.stop_id.tolist() in [["a", "b", "c"], ["c", "b", "a"]]
    assert st.dep_s.iloc[0] == st.arr_s.iloc[0]
    assert st.dep_s.iloc[1] - st.arr_s.iloc[1] == 60
    assert st.arr_s.iloc[-1] - st.dep_s.iloc[0] == 3660


def test_original_trip_fields_and_segments_preserved():
    n, d, p = inputs()
    t, _ = build_new_line(n, p, d, 900)
    cols = n.trips.columns.difference(["row_start", "n_rows"])
    pd.testing.assert_frame_equal(n.trips[cols], t.trips.loc[n.trips.index, cols])
    pd.testing.assert_frame_equal(n.segments, t.segments.iloc[: len(n.segments)])


def test_added_blocks_require_same_terminal_and_360_seconds():
    n, d, p = inputs()
    t, l = build_new_line(n, p, d, 900)
    ids = tuple(l.query("action == 'inserted'").trip_id)
    t = assign_added_blocks(t, ids, 360)
    starts = t.stop_times.groupby("trip_id").stop_id.first()
    ends = t.stop_times.groupby("trip_id").stop_id.last()
    for tid, row in t.trips.loc[list(ids)].dropna(subset=["prev_trip"]).iterrows():
        assert row.layover_in_s >= 360
        assert ends[row.prev_trip] == starts[tid]
        assert row.prev_trip in ids


def test_no_source_mutation_or_id_collision():
    n, d, p = inputs()
    before = n.stop_times.copy(deep=True)
    t, _ = build_new_line(n, p, d, 900)
    pd.testing.assert_frame_equal(before, n.stop_times)
    with pytest.raises(ValueError, match="koliz"):
        build_new_line(t, p, d, 900)
