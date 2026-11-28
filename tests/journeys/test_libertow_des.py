from datetime import date

from krakbus.journeys.models import Journey, Leg, StopTime, Trip
from tools.journeys.compare_libertow_des import _planned_outcome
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
