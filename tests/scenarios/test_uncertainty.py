from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.uncertainty import summarize_effects
from tests.scenarios.test_inputs import protocol


def metric_rows():
    return pd.DataFrame(
        [
            {
                "service_date": "2026-10-14",
                "replication": r,
                "variant": v,
                "route_id": "A",
                "other_route": "",
                "position_bin": -1,
                "metric": "delay_median_s",
                "value": 10 * r + (5 if v == "half" else 0),
                "unit": "s",
                "n": 10,
                "status": "ok",
            }
            for r in range(3)
            for v in ("baseline", "half")
        ]
    )


def test_paired_ci_known_effect_and_order(workspace):
    p = replace(protocol(workspace), replications=3)
    data = metric_rows()
    result = summarize_effects(data, p)
    half = result.query("variant == 'half'").iloc[0]
    assert (half.effect, half.ci_low, half.ci_high) == (5, 5, 5)
    base = result.query("variant == 'baseline'").iloc[0]
    assert base.effect == base.ci_low == base.ci_high == 0
    pd.testing.assert_frame_equal(
        result, summarize_effects(data.sample(frac=1, random_state=4), p)
    )


@pytest.mark.parametrize("damage", ["missing", "duplicate"])
def test_broken_pairs_refused(workspace, damage):
    p = replace(protocol(workspace), replications=3)
    data = metric_rows()
    data = data.iloc[1:] if damage == "missing" else pd.concat([data, data.iloc[:1]])
    with pytest.raises(ValueError, match="par|replik"):
        summarize_effects(data, p)
