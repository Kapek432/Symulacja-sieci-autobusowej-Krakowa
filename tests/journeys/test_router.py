from dataclasses import replace
from datetime import date

import pytest

from krakbus.journeys.models import (
    Stop,
    StopTime,
    Timetable,
    TransferRule,
    Trip,
    WalkLink,
)
from krakbus.journeys.router import earliest_journey
from krakbus.journeys.walking import WalkingNetwork, load_limits

DAY = date(2026, 10, 8)


def trip(tid, *visits):
    return Trip(tid, tid, DAY, tuple(StopTime(*v) for v in visits))


def run(
    trips, *, edges=(), rules=(), limits=None, origin="a", destination="z", nodes=()
):
    stops = {
        v.stop_id: Stop(v.stop_id, v.stop_id, 50, 20) for t in trips for v in t.stops
    }
    walknodes = set(stops) | set(nodes) | {origin, destination}
    return earliest_journey(
        Timetable(tuple(trips), stops, tuple(rules)),
        WalkingNetwork(walknodes, list(edges)),
        origin,
        destination,
        0,
        limits or load_limits(),
    )


def test_transfer_at_exact_buffer_and_one_second_too_late():
    first = trip("first", ("a", 30, 30), ("b", 100, 100))
    assert (
        run([first, trip("second", ("b", 160, 160), ("z", 200, 200))]).arrival_s == 200
    )
    assert (
        run([first, trip("second", ("b", 159, 159), ("z", 200, 200))]).status
        == "no_connection"
    )


def test_three_rides_allowed_four_rejected():
    trips = [
        trip(str(i), (a, s, s), (b, s + 10, s + 10))
        for i, (a, b, s) in enumerate(
            [("a", "b", 30), ("b", "c", 100), ("c", "d", 170), ("d", "z", 240)]
        )
    ]
    assert run(trips, destination="d").transfers == 2
    assert run(trips).status == "no_connection"


def test_no_pickup_no_dropoff_and_no_magic_between_platforms():
    assert (
        run([trip("x", ("a", 30, 30, False, True), ("z", 50, 50))]).status
        == "no_connection"
    )
    assert (
        run([trip("x", ("a", 30, 30), ("z", 50, 50, True, False))]).status
        == "no_connection"
    )
    trips = [
        trip("x", ("a", 30, 30), ("b", 50, 50)),
        trip("y", ("c", 120, 120), ("z", 150, 150)),
    ]
    assert run(trips).status == "no_connection"
    assert run(trips, edges=[WalkLink("b", "c", 13)]).arrival_s == 150


def test_transfer_rules_forbid_or_increase_minimum_and_respect_specificity():
    ts = [
        trip("x", ("a", 30, 30), ("b", 100, 100)),
        trip("y", ("b", 160, 160), ("z", 200, 200)),
    ]
    assert run(ts, rules=[TransferRule("b", "b", 3)]).status == "no_connection"
    assert run(ts, rules=[TransferRule("b", "b", 2, 61)]).status == "no_connection"
    assert (
        run(
            ts,
            rules=[
                TransferRule("b", "b", 3),
                TransferRule("b", "b", 0, 0, from_trip="x", to_trip="y"),
            ],
        ).arrival_s
        == 200
    )


def test_walking_only_horizon_and_components():
    j = run([], edges=[WalkLink("a", "z", 130)])
    assert j.arrival_s == 100 and j.walk_s == 100 and j.wait_s == j.ride_s == 0
    assert run([trip("x", ("a", 30, 30), ("z", 7201, 7201))]).status == "no_connection"
    j = run(
        [trip("x", ("b", 100, 100), ("c", 200, 200))],
        edges=[WalkLink("a", "b", 13), WalkLink("c", "z", 26)],
    )
    assert j.arrival_s == 220
    assert j.walk_s == 30 and j.wait_s == 90 and j.ride_s == 100
    assert j.total_s == j.walk_s + j.wait_s + j.ride_s


def test_later_label_with_less_walking_survives():
    # Pierwszy stan na b: 1900 m; drugi: 100 m. Tylko drugi ma budżet na dalsze 200 m.
    limits = replace(load_limits(), access_limit_m=2000, walking_speed_m_s=10)
    ts = [
        trip("early", ("p", 220, 220), ("b", 250, 250)),
        trip("late", ("q", 40, 40), ("b", 260, 260)),
        trip("last", ("c", 350, 350), ("z", 400, 400)),
    ]
    j = run(
        ts,
        edges=[
            WalkLink("a", "p", 1900),
            WalkLink("a", "q", 100),
            WalkLink("b", "c", 200),
        ],
        limits=limits,
    )
    assert j.arrival_s == 400 and j.walk_m == 300
    assert [leg.trip_id for leg in j.legs if leg.kind == "ride"] == ["late", "last"]


def test_later_label_with_fewer_rides_survives():
    ts = [
        trip("one", ("a", 30, 30), ("p", 40, 40)),
        trip("two", ("p", 100, 100), ("b", 110, 110)),
        trip("direct", ("a", 30, 30), ("b", 120, 120)),
        trip("three", ("b", 180, 180), ("c", 190, 190)),
        trip("four", ("c", 250, 250), ("z", 260, 260)),
    ]
    j = run(ts)
    assert j.arrival_s == 260 and j.transfers == 2
    assert j.legs[1].trip_id == "direct"  # Pierwszy leg to oczekiwanie.


def test_lexicographic_tie_and_added_service_monotonicity():
    slow = trip("slow", ("a", 40, 40), ("z", 100, 100))
    fast = trip("fast", ("a", 50, 50), ("z", 80, 80))
    assert run([slow, fast]).arrival_s <= run([slow]).arrival_s
    tie = trip("aaa", ("a", 50, 50), ("z", 80, 80))
    assert [l.trip_id for l in run([fast, tie]).legs if l.kind == "ride"] == ["aaa"]


def test_invalid_graph_is_error_not_missing_connection():
    stops = {"a": Stop("a", "a", 50, 20), "z": Stop("z", "z", 50, 20)}
    with pytest.raises(ValueError):
        earliest_journey(
            Timetable((), stops), WalkingNetwork({"a"}, []), "a", "z", 0, load_limits()
        )


def test_independent_small_connection_enumeration():
    # Niezależny przegląd maksymalnie dwóch bezpośrednich kursów bez dojść.
    ts = [
        trip("ab", ("a", 30, 30), ("b", 90, 90)),
        trip("bz1", ("b", 150, 150), ("z", 240, 240)),
        trip("bz2", ("b", 180, 180), ("z", 210, 210)),
        trip("az", ("a", 60, 60), ("z", 300, 300)),
    ]
    candidates = [
        t.stops[-1].arrival_s
        for t in ts
        if t.stops[0].stop_id == "a"
        and t.stops[-1].stop_id == "z"
        and t.stops[0].departure_s >= 30
    ]
    for a in ts:
        for b in ts:
            if (
                a.stops[0].stop_id == "a"
                and a.stops[-1].stop_id == b.stops[0].stop_id
                and b.stops[-1].stop_id == "z"
                and a.stops[0].departure_s >= 30
                and a.stops[-1].arrival_s + 60 <= b.stops[0].departure_s
            ):
                candidates.append(b.stops[-1].arrival_s)
    assert run(ts).arrival_s == min(candidates) == 210


def test_parent_station_transfer_applies_to_child_platform():
    a, b, z = (
        Stop("a", "a", 50, 20),
        Stop("b", "b", 50, 20, parent_station="station"),
        Stop("z", "z", 50, 20),
    )
    stations = {"a": a, "b": b, "z": z, "station": Stop("station", "station", 50, 20)}
    ts = (
        trip("x", ("a", 30, 30), ("b", 100, 100)),
        trip("y", ("b", 160, 160), ("z", 200, 200)),
    )
    data = Timetable(ts, stations, (TransferRule("station", "station", 3),))
    walking = WalkingNetwork(set(stations), [])
    assert (
        earliest_journey(data, walking, "a", "z", 0, load_limits()).status
        == "no_connection"
    )


def test_review_intermediate_earlier_arrival_does_not_erase_final_path_tie():
    earlier = trip("z", ("a", 30, 30), ("b", 100, 100))
    later = trip("a", ("a", 30, 30), ("b", 110, 110))
    last = trip("last", ("b", 200, 200), ("z", 300, 300))
    journey = run([earlier, later, last])
    assert [leg.trip_id for leg in journey.legs if leg.kind == "ride"] == ["a", "last"]
