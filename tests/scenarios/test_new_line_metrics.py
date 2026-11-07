"""Bezpośrednia oferta OD i sparowana niepewność bez fikcyjnych zer."""

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.new_line_metrics import (
    paired_new_line_summary,
    score_direct_relations,
)


def plan(starts=(25200, 25260, 25380), stops=("a", "b")):
    return pd.DataFrame(
        [
            {
                "trip_id": f"t{i}",
                "stop_sequence": j,
                "stop_id": s,
                "dep_s": start + j * 10,
                "arr_s": start + j * 10,
            }
            for i, start in enumerate(starts)
            for j, s in enumerate(stops)
        ]
    )


def score(p):
    return score_direct_relations(p, p, (("a", "b"),), (25200, 68400)).iloc[0]


def test_ordered_od_filters_all_routes():
    p = plan()
    back = plan((25500,), ("b", "a"))
    back.trip_id = "other"
    assert score(pd.concat([p, back])).n_departures == 3


def test_repeated_stop_counts_departure_once_if_destination_later():
    assert score(plan(stops=("a", "b", "b"))).n_departures == 3


def test_empty_service_wait_is_nan():
    row = score(plan(stops=("b", "a")))
    assert row.n_departures == 0 and np.isnan(row.W_s)


def test_half_open_origin_window_drops_crossing_gaps():
    row = score(plan((25199, 25200, 25260, 68400)))
    assert row.n_departures == 2 and row.n_headways == 1 and row.coverage_s == 60


def test_one_gap_has_wait_but_undefined_cv():
    row = score(plan((25200, 25260)))
    assert row.W_s == 30 and np.isnan(row.CV)


def test_wait_formula_and_coverage():
    row = score(plan())
    assert row.W_s == 50 and row.coverage_s == 180
    assert row.CV == pytest.approx(1 / 3)


def test_paired_bootstrap_equal_day_weights():
    rows = []
    for day, n, value in [("d1", 10, 10.0), ("d2", 1, 30.0)]:
        for rep in range(n):
            for offer, v in [("baseline", 0.0), ("new_line", value)]:
                rows.append(
                    {
                        "day": day,
                        "rep": rep,
                        "offer": offer,
                        "model": "frequent",
                        "headway_s": 900,
                        "relation": "a>b",
                        "W_s": v,
                    }
                )
    result = paired_new_line_summary(pd.DataFrame(rows), resamples=100, seed=1)
    row = result.query("metric == 'W_s' and offer == 'new_line'").iloc[0]
    assert row.delta == 20 and row.ci_low == 20 and row.ci_high == 20
