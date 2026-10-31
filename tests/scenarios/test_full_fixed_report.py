import copy
import json

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.full_fixed_report import report_full, transition_summary
from krakbus.validation.artifacts import open_run


def fixture():
    raw = {
        "days": ["d1", "d2"],
        "replications": 30,
        "layover_factors": [0.5, 1, 1.5],
        "affected_threshold_s": 30,
        "bootstrap": {"seed": 1421, "resamples": 100, "confidence": 0.95},
    }
    records = []
    for day in raw["days"]:
        for rep in range(30):
            for m, value in [(0.5, 10), (1, 0), (1.5, 0)]:
                for metric, v in [
                    ("affected_fraction", value / 100),
                    ("indirect_affected", value),
                ]:
                    records.append(
                        {
                            "scope": "city",
                            "source": "a",
                            "amplitude_s": 300,
                            "threshold_s": 30,
                            "service_date": day,
                            "replication": rep,
                            "factor": m,
                            "metric": metric,
                            "value": v,
                        }
                    )
    return pd.DataFrame(records), raw


def test_empirical_extinction_tail_and_simultaneous_paired_bands():
    m, raw = fixture()
    result, bands = transition_summary(m, raw)
    assert result.empirical_extinction_factor.iloc[0] == 1
    assert json.loads(result.fastest_intervals.iloc[0]) == [[0.5, 1.0]]
    assert result.zero_block_pointwise_upper95.iloc[0] > 0.09
    assert (
        result.zero_block_simultaneous_m_upper95.iloc[0]
        > result.zero_block_pointwise_upper95.iloc[0]
    )
    np.testing.assert_allclose(bands.simultaneous_low, bands.effect)
    np.testing.assert_allclose(bands.simultaneous_high, bands.effect)
    # Nawet pojedyncza propagacja w większym m uniemożliwia wcześniejszą granicę.
    m.loc[
        m.factor.eq(1.5) & m.metric.eq("indirect_affected") & m.replication.eq(0),
        "value",
    ] = 1
    result, _ = transition_summary(m, raw)
    assert result.empirical_extinction_factor.isna().all()
    assert result.extinction_status.iloc[0] == "right_censored_gt_max_factor"


def test_transition_refuses_missing_days_duplicates_and_nonfinite():
    m, raw = fixture()
    for bad in [
        m.iloc[1:],
        pd.concat([m, m.iloc[:1]], ignore_index=True),
        m.assign(value=np.nan),
    ]:
        with pytest.raises(ValueError):
            transition_summary(bad, copy.deepcopy(raw))


@pytest.mark.parametrize("n", [3, 30])
def test_report_refuses_incomplete_full_n(tmp_path, n):
    output = tmp_path / "run"
    open_run(
        output,
        {"revision": "C4-full-fixed-grid-v1", "protocol": {"replications": n}},
        resume=False,
    )
    with pytest.raises(ValueError, match="brak wejść" if n == 30 else "N=30"):
        report_full(output)
