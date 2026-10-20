from dataclasses import replace

import pandas as pd
import pytest

from krakbus.validation.protocol import load_protocol
from krakbus.validation.uncertainty import summarize_days


def test_bootstrap_samples_whole_paired_days(workspace):
    p = replace(load_protocol(workspace[2]), bootstrap_resamples=1000)
    rows = []
    for variant, values in [
        ("m3", [10.0, 20.0, 30.0]),
        ("schedule", [0.0, 10.0, 20.0]),
    ]:
        for day, value, n in zip(["d1", "d2", "d3"], values, [1000, 1, 1]):
            rows.append(
                {
                    "service_date": day,
                    "route_id": "A",
                    "variant": variant,
                    "cohort": "valid",
                    "model_mode": "temporal_route",
                    "metric": "rmse_s",
                    "value": value,
                    "n": n,
                    "status": "ok",
                }
            )
    result = summarize_days(pd.DataFrame(rows), p)
    main = result.loc[result.variant.eq("m3") & result.comparison.eq("absolute")].iloc[
        0
    ]
    difference = result.loc[
        result.variant.eq("m3") & result.comparison.eq("minus:schedule")
    ].iloc[0]
    assert main.value == pytest.approx(20.0)
    assert main.n_days == 3
    assert main.status == "few_days"
    assert difference.value == difference.ci_low == difference.ci_high == 10.0


def test_cohorts_never_pooled(workspace):
    p = load_protocol(workspace[2])
    rows = [
        {
            "service_date": "d",
            "route_id": "A",
            "variant": "m3",
            "cohort": c,
            "model_mode": "temporal_route",
            "metric": "rmse_s",
            "value": v,
            "n": 10,
            "status": "ok",
        }
        for c, v in [("valid", 10.0), ("weekend", 1000.0)]
    ]
    result = summarize_days(pd.DataFrame(rows), p)
    assert sorted(result.value.tolist()) == [10.0, 1000.0]
