from datetime import date

from krakbus.journeys.models import Journey, Leg, StopTime, Trip
from tools.journeys.compare_libertow_des import (
    _planned_outcome,
    _select_coordinated_235,
)
from tools.journeys.compare_libertow_offers import _trips_touching_endpoints


def test_planned_outcome_distinguishes_early_first_departure_and_lost_transfer():
    journey = Journey(
        "found",
        0,
        1200,
        (
            Leg("ride", "a", "b", 60, 600, 0, "first"),
            Leg("ride", "b2", "c", 900, 1200, 0, "second"),
        ),
    )
    clocks = {
        ("first", "a", 60, "dep"): 15,
        ("first", "b", 600, "arr"): 700,
        ("second", "b2", 900, "dep"): 900,
    }
    assert _planned_outcome(journey, clocks, 300) == "utracona_przesiadka"
    clocks["second", "b2", 900, "dep"] = 1000
    assert _planned_outcome(journey, clocks, 300) == "mozliwa"
    clocks["first", "a", 60, "dep"] = -1
    assert _planned_outcome(journey, clocks, 300) == "odjazd_przed_startem"


def test_one_transfer_scope_keeps_all_trips_touching_either_endpoint():
    day = date(2026, 11, 13)
    first = Trip(
        "first", "235", day, (StopTime("school", 30, 30), StopTime("other", 50, 50))
    )
    second = Trip(
        "second", "283", day, (StopTime("other", 60, 60), StopTime("maki", 80, 80))
    )
    unrelated = Trip(
        "unrelated",
        "193",
        day,
        (StopTime("other", 40, 40), StopTime("elsewhere", 90, 90)),
    )
    assert _trips_touching_endpoints(
        (first, second, unrelated), {"school", "maki"}
    ) == (first, second)


def test_coordination_keeps_the_number_of_courses_and_exact_occupied_hours():
    same = (object(), object())
    cheapest = (object(),)
    reference = (same, 30.0, 0)
    candidates = (
        (0, same, 30.0),
        (5, same, 30.0),
        (10, cheapest, 30.0),
        (15, same, 29.0),
    )
    scores = {0: (0, 300), 5: (0, 270), 10: (0, 180), 15: (0, 150)}

    winner, audit = _select_coordinated_235(
        candidates, reference, lambda offset, _: scores[offset]
    )

    assert winner == (same, 30.0, 5)
    assert {row["offset_min"] for row in audit} == {0, 5}
