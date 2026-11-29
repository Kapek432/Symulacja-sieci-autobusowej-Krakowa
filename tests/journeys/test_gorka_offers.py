from datetime import date

from krakbus.journeys.models import StopTime, Trip
from tools.journeys.compare_gorka_offers import (
    BAREI_OUT,
    _day_start,
    _fleet,
    _join,
    _retime_blocks,
    _scores,
)


def test_join_enables_boarding_and_alighting_at_both_intermediate_platforms():
    left = (StopTime("a", 0, 0, True, False), StopTime("b", 60, 60, False, True))
    right = (StopTime("c", 0, 0, True, False), StopTime("d", 60, 60, False, True))
    joined = _join(left, right, 120)

    assert [p.stop_id for p in joined] == ["a", "b", "c", "d"]
    assert [p.arrival_s for p in joined] == [0, 60, 180, 240]
    assert all(p.pickup and p.dropoff for p in joined[1:3])

    same = _join(left, (StopTime("b", 0, 0, True, False), right[-1]), 30)
    assert [p.stop_id for p in same] == ["a", "b", "d"]
    assert same[1] == StopTime("b", 60, 90)
    assert same[-1].arrival_s == 150


def test_fleet_cannot_reuse_bus_before_turnaround_or_at_another_terminal():
    day = date(2026, 11, 14)
    first = Trip("first", "line", day, (StopTime("a", 0, 0), StopTime("b", 600, 600)))

    def following(start, origin, destination):
        return Trip(
            "second",
            "line",
            day,
            (
                StopTime(origin, start, start),
                StopTime(destination, start + 600, start + 600),
            ),
        )

    assert _fleet((first, following(960, "b", "a")))[0] == 1
    assert _fleet((first, following(959, "b", "a")))[0] == 2
    assert _fleet((first, following(960, "a", "b")))[0] == 2


def test_transfer_scores_use_same_arrivals_for_all_shifts():
    scores = list(
        _scores(iter([([(900, 100, "east")], [1200], [(900, 100)], [(1200, "west")])]))
    )

    assert len(scores) == 11
    assert all(row["east_n"] == row["west_n"] == 1 for row in scores)
    zero, one = scores[5:7]
    assert (zero["east_min"], zero["west_min"]) == (5, 5)
    assert (one["east_min"], one["west_min"]) == (4, 6)


def test_retime_keeps_block_bounds_and_enforces_original_turnaround():
    day = date(2026, 11, 14)
    origin = _day_start(day) + 19 * 3600

    def trip(tid, start, finish):
        return Trip(
            tid,
            "A:128",
            day,
            (
                StopTime("depot", origin + start, origin + start),
                StopTime(BAREI_OUT, origin + finish, origin + finish),
            ),
        )

    block = [trip("first", 0, 120), trip("middle", 600, 720), trip("last", 1140, 1260)]
    assert _retime_blocks([block], day, 1, 0) == {"middle": 60}
    assert _retime_blocks([block], day, 2, 0) is None
