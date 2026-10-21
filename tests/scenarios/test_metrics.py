import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.metrics import score_replication, waiting_time
from krakbus.scenarios.protocol import MetricSettings


def rows(schedule=(21600, 21660, 21780), delays=(0, 10, 20)):
    plan = pd.DataFrame(
        {
            "service_date": ["2026-10-14"] * 3,
            "trip_id": ["a", "b", "c"],
            "stop_sequence": [1] * 3,
            "route_id": ["A"] * 3,
            "direction_id": ["0"] * 3,
            "stop_id": ["s"] * 3,
            "arr_s": schedule,
            "dep_s": schedule,
            "block_key": ["a", "b", "c"],
            "position": [0.0] * 3,
            "prev_trip": [None] * 3,
            "layover_in_s": [np.nan] * 3,
            "next_sequence": [np.nan] * 3,
            "to_stop": [None] * 3,
        }
    )
    events = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=delays,
        dep_delay_s=delays,
        vehicle_id=["a", "b", "c"],
        variant="baseline",
        replication=0,
    )
    return plan, events


def val(frame, metric):
    return frame.loc[frame.metric.eq(metric), "value"].iloc[0]


def test_delay_and_waiting_definitions():
    plan, events = rows()
    metrics = score_replication(events, plan, MetricSettings(min_n=2, min_headway_s=1))
    assert val(metrics, "delay_median_s") == 10
    assert val(metrics, "delay_p90_s") == 18
    assert waiting_time(np.array([60.0, 120.0])) == 50
    assert (
        val(metrics, "sigma_e_s") == 0
    )  # both planned-neighbour headway errors are 10


def test_wait_actual_order_overtaking_and_midnight():
    plan, events = rows(schedule=(86300, 86360, 86480), delays=(0, 180, 0))
    settings = MetricSettings(
        min_n=2, min_headway_s=1, analysis_start_s=86000, analysis_end_s=87000
    )
    metrics = score_replication(events, plan, settings)
    # Actual times 86300, 86480, 86540 -> headways 180,60; W=75.
    assert val(metrics, "waiting_s") == 75
    assert val(metrics, "sigma_e_s") == pytest.approx(np.std([180, -180], ddof=1))


def test_undefined_correlation_missing_and_incomplete_support_refused():
    plan, events = rows()
    metrics = score_replication(events, plan, MetricSettings(min_n=2, min_headway_s=1))
    row = metrics.loc[metrics.metric.eq("loop_transfer_r")].iloc[0]
    assert np.isnan(row.value)
    assert row.status != "ok"
    with pytest.raises(ValueError, match="wsparci"):
        score_replication(events.iloc[1:], plan, MetricSettings(min_n=2))


def test_valid_days_with_different_headway_support_keep_fixed_grid(workspace):
    from dataclasses import replace

    from krakbus.scenarios.uncertainty import summarize_effects
    from tests.scenarios.test_inputs import protocol

    settings = MetricSettings(min_n=2, min_headway_s=100)
    results = []
    for day, schedule in [
        ("2026-10-14", (21600, 21800, 22000)),
        ("2026-10-15", (21600, 21630, 21660)),
    ]:
        for r in range(2):
            for variant in ("baseline", "half"):
                plan, ev = rows(schedule=schedule)
                plan["service_date"] = day
                ev = ev.assign(service_date=day, replication=r, variant=variant)
                results.append(score_replication(ev, plan, settings))
    p = replace(
        protocol(workspace), days=("2026-10-14", "2026-10-15"), metrics=settings
    )
    summary = summarize_effects(pd.concat(results), p)
    bins = summary.loc[summary.metric.eq("sigma_e_position_s")]
    assert len(bins) == 20
    assert bins.status.eq("undefined_metric").all()
