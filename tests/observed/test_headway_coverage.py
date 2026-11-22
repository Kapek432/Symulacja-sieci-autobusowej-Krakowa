import numpy as np
import pandas as pd
import pytest

from krakbus.observed.headway_coverage import (
    coverage_visits,
    observed_gaps,
    summarize_coverage,
)

DAY = "2026-10-08"
START = 1_791_410_400.0


def plan():
    return pd.DataFrame(
        [
            (DAY, trip, seq, stop, "179", "0", arrival + offset, arrival + offset)
            for trip, arrival in [("a", 25200), ("b", 25800), ("c", 26400)]
            for seq, stop, offset in [
                (10, "first", -60),
                (30, "mid", 0),
                (70, "last", 60),
            ]
        ],
        columns=[
            "service_date",
            "trip_id",
            "stop_sequence",
            "stop_id",
            "route_id",
            "direction_id",
            "arr_s",
            "dep_s",
        ],
    )


def events(trips=("a", "b", "c")):
    p = plan().query("stop_id == 'mid' and trip_id in @trips").copy()
    return p.assign(
        vehicle_id=p.trip_id.map({"a": "v1", "b": "v2", "c": "v3"}),
        arr_ts=START + p.arr_s + 20,
        dep_ts=START + p.dep_s + 40,
        arr_delay_s=20.0,
        dep_delay_s=40.0,
        arr_good=True,
        dep_good=True,
    )


def reports():
    return pd.DataFrame(
        [
            ("v1", "a", 30, START + 25220, 1),
            ("v1", "a", 30, START + 25220, 1),
            ("v1", "a", 30, START + 25210, 0),
            ("v2", "b", 30, START + 25810, 2),
        ],
        columns=[
            "vehicle_id",
            "trip_id",
            "current_stop_sequence",
            "veh_ts",
            "current_status",
        ],
    )


def measure(p=None, e=None, r=None):
    return coverage_visits(
        plan() if p is None else p,
        events() if e is None else e,
        reports() if r is None else r,
        day_start=START,
        start_s=18000,
        end_s=82800,
        window_s=7200,
        headway_bins_s=[0, 300, 600, 900, 86400],
    )


def test_missing_middle_bus_keeps_scheduled_predecessor():
    visits = measure(e=events(("a", "c"))).set_index("trip_id")
    assert visits.loc["c", "prev_trip_id"] == "b"
    assert visits.loc["c", "scheduled_headway_s"] == 600
    assert not visits.loc["c", "pair_observed"]
    assert pd.isna(visits.loc["c", "paired_headway_s"])
    gaps = observed_gaps(visits.reset_index())
    assert len(gaps) == 1
    assert gaps.iloc[0].observed_prev_trip_id == "a"
    assert gaps.iloc[0].observed_headway_s == 1200
    assert gaps.iloc[0].skipped_planned_visits == 1
    summary = summarize_coverage(visits.reset_index(), ["service_date"])
    assert summary.iloc[0].n_visits == 3
    assert summary.iloc[0].n_pairs == 2
    assert summary.iloc[0].n_observed_pairs == 0
    assert summary.iloc[0].pair_coverage == 0


def test_unique_reports_include_all_statuses_and_missing_is_not_zero_share():
    visits = measure().set_index("trip_id")
    assert visits.loc["a", "n_reports"] == 2
    assert visits.loc["a", "n_status1"] == 1
    assert visits.loc["a", "status1_share"] == 0.5
    assert visits.loc["b", "status1_share"] == 0
    assert pd.isna(visits.loc["c", "status1_share"])
    summary = summarize_coverage(visits.reset_index(), ["service_date"]).iloc[0]
    assert summary.n_reports == 3
    assert summary.status1_share == pytest.approx(1 / 3)
    assert summary.n_observed_pairs == 2
    assert summary.median_dwell_s == 20


def test_quality_ambiguity_and_missing_departure_are_not_imputed():
    e = events()
    e.loc[e.trip_id.eq("a"), "dep_good"] = False
    e.loc[e.trip_id.eq("b"), "arr_good"] = False
    e = pd.concat([e, e.loc[e.trip_id.eq("c")].assign(vehicle_id="other")])
    visits = measure(e=e).set_index("trip_id")
    assert visits.loc["a", "arrival_observed"]
    assert pd.isna(visits.loc["a", "dwell_s"])
    assert not visits.loc["b", "arrival_observed"]
    assert not visits.loc["c", "arrival_observed"]
    assert visits.loc["c", "ambiguous_vehicle"]
    assert visits.has_event.all()


def test_terminal_predecessor_is_not_replaced_by_earlier_bus():
    p = plan()
    p.loc[(p.trip_id.eq("b")) & p.stop_sequence.eq(70), "stop_id"] = "mid"
    p = p.loc[~(p.trip_id.eq("b") & p.stop_sequence.eq(30))]
    visits = measure(p=p).set_index("trip_id")
    assert visits.loc["c", "prev_trip_id"] == "b"
    assert not visits.loc["c", "pair_eligible"]


def test_ties_and_repeated_stops_do_not_create_valid_pairs():
    p = plan()
    p.loc[p.trip_id.eq("b"), ["arr_s", "dep_s"]] -= 600
    visits = measure(p=p).set_index("trip_id")
    assert not visits.pair_eligible.any()
    p = plan()
    p.loc[p.trip_id.eq("b") & p.stop_sequence.eq(10), "stop_id"] = "mid"
    visits = measure(p=p).set_index("trip_id")
    assert "b" not in visits.index
    assert not visits.loc["c", "pair_eligible"]


def test_directions_are_separate_and_time_window_does_not_skip_predecessor():
    p = plan()
    p.loc[p.trip_id.eq("b"), "direction_id"] = "1"
    visits = measure(p=p).set_index("trip_id")
    assert visits.loc["c", "prev_trip_id"] == "a"
    assert visits.loc["c", "scheduled_headway_s"] == 1200
    assert pd.isna(visits.loc["b", "scheduled_headway_s"])


def test_reordered_and_same_vehicle_pairs_are_distinguished():
    e = events()
    e.loc[e.trip_id.eq("b"), ["arr_delay_s", "dep_delay_s"]] -= 1000
    visits = measure(e=e).set_index("trip_id")
    assert visits.loc["b", "pair_observed"]
    assert visits.loc["b", "paired_headway_s"] == -400
    summary = summarize_coverage(visits.reset_index(), ["service_date"]).iloc[0]
    assert summary.n_reordered_pairs == 1
    e = events().assign(vehicle_id="same")
    assert not measure(e=e).pair_observed.any()


def test_overtaken_observed_bus_is_not_counted_as_missing():
    e = events()
    e.loc[e.trip_id.eq("b"), ["arr_delay_s", "dep_delay_s"]] -= 1000
    gaps = observed_gaps(measure(e=e))
    assert len(gaps) == 2
    assert not gaps.skipped_planned_visits.gt(0).any()
    assert gaps.skipped_planned_visits.isna().all()


def test_empty_inputs_and_duplicate_plan():
    visits = measure(e=events().iloc[:0], r=reports().iloc[:0])
    assert not visits.arrival_observed.any()
    assert observed_gaps(visits).empty
    empty = measure(p=plan().iloc[:0])
    assert empty.empty
    assert summarize_coverage(empty, ["service_date"]).empty
    with pytest.raises(ValueError, match="duplikaty"):
        measure(p=pd.concat([plan(), plan().iloc[:1]]))
    with pytest.raises(ValueError, match="granice"):
        coverage_visits(
            plan(),
            events(),
            reports(),
            day_start=START,
            start_s=18000,
            end_s=82800,
            window_s=7200,
            headway_bins_s=[0, 600, 600],
        )


def test_bin_boundaries_and_actual_gaps_keep_all_adjacent_observations():
    visits = measure()
    assert visits.loc[visits.trip_id.eq("b"), "headway_bin"].iloc[0] == "600-900"
    gaps = observed_gaps(visits)
    assert len(gaps) == 2
    assert (gaps.skipped_planned_visits == 0).all()
    assert np.isfinite(gaps.observed_headway_s).all()
