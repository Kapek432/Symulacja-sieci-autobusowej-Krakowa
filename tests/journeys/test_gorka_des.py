import pandas as pd
import pytest

from krakbus.journeys.models import StopTime, Trip, WalkLink
from krakbus.journeys.walking import WalkingNetwork
from krakbus.sim.network import Network
from tools.journeys.compare_gorka_des import (
    _connections,
    _retime_network,
    _shift_offer,
    _transfer_results,
)
from tools.journeys.compare_gorka_offers import BAREI_BACK, BAREI_OUT, DAYS, _day_start
from tools.journeys.compare_libertow_offers import _shift


def _network():
    trips = pd.DataFrame(
        {
            "route_id": ("128", "128", "128", "139"),
            "block_key": ("block", "block", "block", "other"),
            "start_s": (0.0, 1000.0, 2000.0, 75.0),
            "end_s": (500.0, 1500.0, 2500.0, 575.0),
            "prev_trip": (None, "one", "two", None),
            "layover_in_s": (None, 500.0, 500.0, None),
        },
        index=["one", "two", "three", "four"],
    )
    visits = pd.DataFrame(
        {
            "trip_id": trips.index,
            "arr_s": trips.start_s,
            "dep_s": trips.start_s,
            "t_s": 500.0,
        }
    )
    return Network("2026-11-14", 0, trips, visits, pd.DataFrame())


def test_departure_offset_keeps_trip_ids_and_all_intervals():
    day = DAYS[1]
    trips = tuple(
        Trip(
            f"variant:{i}",
            "variant:test",
            day,
            (StopTime("a", start, start), StopTime("b", start + 600, start + 610)),
        )
        for i, start in enumerate((1000, 2800))
    )
    shifted = _shift_offer(trips, -5)
    assert [trip.trip_id for trip in shifted] == [trip.trip_id for trip in trips]
    assert [trip.stops[0].departure_s for trip in shifted] == [700, 2500]
    assert [
        trip.stops[-1].arrival_s - trip.stops[0].departure_s for trip in shifted
    ] == [600, 600]


def test_retimed_trip_changes_two_layovers_and_retains_segment_times():
    original = _network()
    actual = _retime_network(original, {"A:two": -120})
    assert actual.trips.loc["two", "start_s"] == 880
    assert actual.trips.loc["two", "layover_in_s"] == 380
    assert actual.trips.loc["three", "layover_in_s"] == 620
    assert actual.stop_times.loc["two", "arr_s"] == 880
    assert original.trips.loc["two", "start_s"] == 1000
    pd.testing.assert_series_equal(actual.stop_times.t_s, original.stop_times.t_s)
    pd.testing.assert_series_equal(actual.trips.loc["four"], original.trips.loc["four"])


@pytest.mark.parametrize(
    "trip_id, shift", [("A:one", -10), ("A:two", -150), ("A:four", -1)]
)
def test_retiming_refuses_invalid_shift(trip_id, shift):
    with pytest.raises(ValueError, match="Przesunię"):
        _retime_network(_network(), {trip_id: shift})


def test_barei_can_miss_planned_connection_and_still_catch_next():
    day = DAYS[1]
    start = _day_start(day) + 19 * 3600
    from_stop = "M:3533"
    walking = WalkingNetwork(
        {from_stop, BAREI_BACK, BAREI_OUT, "A:9375", "upstream", "downstream"},
        [WalkLink(from_stop, BAREI_BACK, 125)],
    )
    incoming = Trip(
        "M:feeder",
        "M:152",
        day,
        (
            StopTime("upstream", start - 100, start - 100),
            StopTime(from_stop, start, start),
        ),
    )
    outgoing = Trip(
        "A:planned",
        "A:128",
        day,
        (
            StopTime(BAREI_BACK, start + 180, start + 180),
            StopTime("downstream", start + 250, start + 250),
        ),
    )
    following = Trip(
        "A:next", "A:128", day, tuple(_shift(v, 300) for v in outgoing.stops)
    )
    pairs = _connections((incoming, outgoing, following), walking, day)
    assert len(pairs) == 1
    delayed = Trip(
        incoming.trip_id,
        incoming.route_id,
        day,
        tuple(_shift(v, 40) for v in incoming.stops),
    )
    (row,) = _transfer_results(pairs, (delayed, outgoing, following), walking)
    assert row["transfer_minimum_s"] == 160
    assert row["realized_margin_s"] == -20
    assert not row["caught"]
    assert row["next_gap_s"] == 440
