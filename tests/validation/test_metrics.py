from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.calib.loo_metrics import headway_pairs
from krakbus.validation.inputs import load_inputs
from krakbus.validation.metrics import score
from krakbus.validation.predict import predict_des
from krakbus.validation.protocol import load_protocol


def metric_case(workspace):
    snapshot, registry, config = workspace
    p = load_protocol(config)
    inputs = load_inputs(snapshot, registry, p)
    observed = inputs.observed.head(2).copy()
    observed["arr_delay_s"] = [0.0, 10.0]
    predictions = predict_des(inputs, p, variant="m3")
    return inputs.plan, observed, predictions, p


def test_rmse_uses_replication_mean(workspace):
    plan, obs, pred, p = metric_case(workspace)
    pred.loc[pred.replication.eq(1), "arr_delay_s"] = -20.0
    pred.loc[pred.replication.eq(2), "arr_delay_s"] = 20.0
    result = score(plan, obs, pred, p)["metrics"]
    row = result.loc[result.metric.eq("rmse_s")].iloc[0]
    assert row.value == pytest.approx(np.sqrt(50))
    assert row.n == 2


def test_missing_prediction_refused(workspace):
    plan, obs, pred, p = metric_case(workspace)
    with pytest.raises(ValueError, match="predykcj"):
        score(plan, obs, pred.iloc[1:], p)
    with pytest.raises(ValueError, match="replik"):
        score(plan, obs, pred.loc[pred.replication.eq(1)], p)


def test_missing_entire_cohort_refused(workspace):
    plan, obs, pred, p = metric_case(workspace)
    p = replace(p, cohorts=p.cohorts + (("weekend", ("2026-10-17",)),))
    weekend = obs.assign(service_date="2026-10-17")
    with pytest.raises(ValueError, match="kohort"):
        score(plan, pd.concat([obs, weekend]), pred, p)


def test_no_false_predecessor_across_days():
    plan = pd.DataFrame(
        {
            "service_date": ["2026-10-13", "2026-10-14"],
            "trip_id": ["a", "b"],
            "stop_sequence": [1, 1],
            "route_id": ["A", "A"],
            "direction_id": ["0", "0"],
            "stop_id": ["s", "s"],
            "arr_s": [21600.0, 22200.0],
            "block_key": ["1", "2"],
        }
    )
    values = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=[10.0, 20.0], vehicle_id=["v1", "v2"]
    )
    assert headway_pairs(plan, values).empty


def test_undefined_correlation_is_missing(workspace):
    plan, obs, pred, p = metric_case(workspace)
    result = score(plan, obs, pred, replace(p, min_n=2))["metrics"]
    corr = result.loc[result.metric.eq("successive_course_r")]
    assert corr.value.isna().all()
    assert corr.status.eq("insufficient_pairs").all()
