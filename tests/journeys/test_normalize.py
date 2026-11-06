from dataclasses import replace
from datetime import date, timedelta

import pandas as pd
import pytest

from krakbus.journeys.inputs import query_departure
from krakbus.journeys.models import Stop, StopTime, Timetable, TransferRule, Trip
from krakbus.journeys.normalize import normalize_offer

DAY = date(2026, 10, 6)
EPOCH = query_departure(DAY.isoformat(), 0)


def sources():
    tables = {}
    for ns in ["A", "M", "T"]:
        stops = {
            f"{ns}:{x}": Stop(f"{ns}:{x}", x, 50, 20 + i * 0.001)
            for i, x in enumerate(["a", "b"])
        }
        visits = (
            StopTime(f"{ns}:a", EPOCH + 25200, EPOCH + 25200, False, True),
            StopTime(f"{ns}:b", EPOCH + 25800, EPOCH + 25800, True, False),
        )
        trip = Trip(f"{ns}:t", f"{ns}:r", DAY, visits)
        tables[ns] = Timetable(
            (trip,),
            stops,
            (TransferRule(f"{ns}:a", f"{ns}:b", 3),),
            ({"namespace": ns},),
        )
    return tables


def frames(variant):
    trips = [
        {
            "trip_id": "t",
            "route_id": "r",
            "block_key": "original",
            "start_s": 25200,
            "end_s": 25800,
        }
    ]
    visits = [
        {
            "trip_id": "t",
            "stop_id": "a",
            "stop_sequence": "2",
            "arr_s": 25200,
            "dep_s": 25200,
        },
        {
            "trip_id": "t",
            "stop_id": "b",
            "stop_sequence": "10",
            "arr_s": 25800,
            "dep_s": 25800,
        },
    ]
    if variant != "baseline":
        trips.append(
            {
                "trip_id": "extra",
                "route_id": "new" if variant == "new_line" else "r",
                "block_key": "extra-block",
                "start_s": 25230,
                "end_s": 25830,
            }
        )
        visits.extend(
            {
                **r,
                "trip_id": "extra",
                "arr_s": r["arr_s"] + 30,
                "dep_s": r["dep_s"] + 30,
            }
            for r in list(visits)
        )
    return pd.DataFrame(trips), pd.DataFrame(visits)


def call(variant="baseline", tables=None, **kwargs):
    tables = tables or sources()
    trips, stops = frames(variant)
    options = {
        "service_day": DAY,
        "a_source": tables["A"],
        "common_sources": {ns: tables[ns] for ns in ["M", "T"]},
        "variant": variant,
        "horizon_start_s": EPOCH + 25200,
        "horizon_end_s": EPOCH + 75600,
    }
    if variant != "baseline":
        options["lineage"] = pd.DataFrame(
            [
                {
                    "trip_id": "extra",
                    "source_trip_id": "t" if variant == "strengthening" else None,
                    "action": "inserted",
                }
            ]
        )
    options.update(kwargs)
    return normalize_offer(trips, stops, **options)


def test_baseline_retains_flags_rules_and_only_intersecting_previous_services():
    tables = sources()
    original = tables["A"].trips[0]
    previous = replace(
        original, trip_id="A:previous", service_date=DAY - timedelta(days=1)
    )
    outside = replace(
        previous,
        trip_id="A:outside",
        stops=tuple(
            replace(s, arrival_s=s.arrival_s - 7200, departure_s=s.departure_s - 7200)
            for s in previous.stops
        ),
    )
    tables["A"] = replace(tables["A"], trips=(original, previous, outside))
    result, blocks = call(tables=tables)
    assert blocks == {}
    assert {t.trip_id for t in result.trips} == {"A:t", "A:previous", "M:t", "T:t"}
    assert next(t for t in result.trips if t.trip_id == "A:t") == original
    assert len(result.transfer_rules) == 3
    assert len(result.stops) == 6


def test_strengthening_copies_donor_flags_and_saved_block_times():
    result, blocks = call("strengthening")
    extra = next(t for t in result.trips if t.trip_id == "A:extra")
    assert [(s.pickup, s.dropoff) for s in extra.stops] == [
        (False, True),
        (True, False),
    ]
    assert [s.stop_id for s in extra.stops] == ["A:a", "A:b"]
    assert extra.stops[0].departure_s == EPOCH + 25230
    assert blocks == {"extra-block": ["A:extra"]}


def test_new_line_requires_explicit_policy_and_uses_terminal_roles():
    with pytest.raises(ValueError, match="polityk"):
        call("new_line")
    result, _ = call("new_line", new_line_flag_policy="regular_intermediate")
    extra = next(t for t in result.trips if t.trip_id == "A:extra")
    assert [(s.pickup, s.dropoff) for s in extra.stops] == [
        (True, False),
        (False, True),
    ]


def test_missing_source_or_donor_is_not_invented():
    tables = sources()
    tables["A"] = replace(tables["A"], trips=())
    with pytest.raises(ValueError):
        call(tables=tables)
    with pytest.raises(ValueError):
        call(
            "strengthening",
            lineage=pd.DataFrame(
                [
                    {
                        "trip_id": "extra",
                        "source_trip_id": "missing",
                        "action": "inserted",
                    }
                ]
            ),
        )


@pytest.mark.parametrize(
    "problem",
    [
        "duplicate_trip",
        "bad_sequence",
        "unknown_stop",
        "bad_route",
        "bad_time",
        "missing_original",
    ],
)
def test_bad_plan_is_rejected(problem):
    tables = sources()
    trips, stops = frames("baseline")
    if problem == "duplicate_trip":
        trips = pd.concat([trips, trips], ignore_index=True)
    elif problem == "bad_sequence":
        stops.loc[1, "stop_sequence"] = "2"
    elif problem == "unknown_stop":
        stops.loc[1, "stop_id"] = "unknown"
    elif problem == "bad_route":
        trips.loc[0, "route_id"] = "different"
    elif problem == "bad_time":
        stops.loc[1, "arr_s"] = 25100
    else:
        trips = trips.iloc[:0]
        stops = stops.iloc[:0]
    with pytest.raises(ValueError):
        normalize_offer(
            trips,
            stops,
            service_day=DAY,
            a_source=tables["A"],
            common_sources={ns: tables[ns] for ns in ["M", "T"]},
            variant="baseline",
            horizon_start_s=EPOCH + 25200,
            horizon_end_s=EPOCH + 75600,
        )


def test_only_explicit_additional_stop_definition_can_extend_new_line():
    tables = sources()
    trips, stops = frames("new_line")
    stops.loc[(stops.trip_id == "extra") & (stops.stop_id == "b"), "stop_id"] = (
        "historical"
    )
    extra = Stop("A:historical", "Historyczny", 50.02, 20, "461-82")
    result, _ = normalize_offer(
        trips,
        stops,
        service_day=DAY,
        a_source=tables["A"],
        common_sources={ns: tables[ns] for ns in ["M", "T"]},
        variant="new_line",
        horizon_start_s=EPOCH + 25200,
        horizon_end_s=EPOCH + 75600,
        lineage=pd.DataFrame(
            [{"trip_id": "extra", "source_trip_id": None, "action": "inserted"}]
        ),
        new_line_flag_policy="regular_intermediate",
        additional_stops={extra.stop_id: extra},
    )
    assert result.stops[extra.stop_id] == extra
    assert next(t for t in result.trips if t.trip_id == "A:t") == tables["A"].trips[0]
