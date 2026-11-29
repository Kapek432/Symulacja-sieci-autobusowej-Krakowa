from datetime import date

import pytest

from krakbus.journeys.models import StopTime
from tools.journeys.compare_libertow_offers import (
    _join_at_korabniki,
    _school_wait_s,
    _two_bus_offer,
)


def test_join_keeps_one_platform_and_charges_the_maneuver():
    inbound = (StopTime("east", 0, 0), StopTime("03", 100, 100))
    outbound = (StopTime("01", 0, 0), StopTime("north", 70, 70))

    joined = _join_at_korabniki(inbound, outbound, 120)

    assert [(s.stop_id, s.arrival_s, s.departure_s) for s in joined] == [
        ("east", 0, 0),
        ("03", 100, 220),
        ("north", 290, 290),
    ]
    assert joined[1].pickup and joined[1].dropoff


def test_two_bus_offer_rejects_insufficient_turnaround():
    patterns = (
        (StopTime("a", 0, 0), StopTime("b", 44 * 60, 44 * 60)),
        (StopTime("b", 0, 0), StopTime("a", 36 * 60, 36 * 60)),
    )
    with pytest.raises(ValueError, match="obrót"):
        _two_bus_offer(date(2026, 11, 13), "new", patterns, 45, 6)

    trips, hours = _two_bus_offer(date(2026, 11, 13), "new", patterns, 50, 6)
    assert len(trips) == 36
    assert len({trip.trip_id for trip in trips}) == len(trips)
    assert hours == pytest.approx((17 * 50 * 2 + 44 + 36) / 60)


def test_school_wait_counts_both_directions_without_using_passenger_destinations():
    day = date(2026, 11, 13)
    pattern = (
        (StopTime("a", 0, 0), StopTime("A:10732", 60, 60), StopTime("b", 120, 120)),
        (StopTime("b", 0, 0), StopTime("A:10733", 60, 60), StopTime("a", 120, 120)),
    )
    base, base_hours = _two_bus_offer(day, "dodatkowe_235", pattern, 40, 6)
    staggered, hours = _two_bus_offer(
        day, "dodatkowe_235", pattern, 40, 6, offset_min=10
    )

    assert hours == base_hours
    assert _school_wait_s(base + staggered, day) < _school_wait_s(base, day)
