from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.protocol import SegmentShock, Variant
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model


def test_only_selected_segment_and_half_open_window_change(small_net):
    model = zero_model()
    noise = draw_noise(small_net, model, 4)
    old = noise.u.copy()
    shock = SegmentShock("s2", "s3", 21600, 22500, 120)
    changed = apply_shocks(noise, small_net, model, (shock,))
    segment = small_net.segments.query("from_stop == 's2' and to_stop == 's3'").index[0]
    expected = old.copy()
    expected[segment, 24] += 120
    np.testing.assert_array_equal(changed.u, expected)
    np.testing.assert_array_equal(noise.u, old)
    assert changed.eta is noise.eta
    assert changed.delta is noise.delta
    exposure = shock_exposure(small_net, (shock,))
    assert set(exposure.trip_id) == {"A0", "B0"}
    assert exposure.dep_s.lt(22500).all()


def test_zero_identity_and_absent_segment_refused(small_net):
    model = zero_model()
    noise = draw_noise(small_net, model, 4)
    result = apply_shocks(
        noise, small_net, model, (SegmentShock("s2", "s3", 21600, 22500, 0),)
    )
    np.testing.assert_array_equal(noise.u, result.u)
    with pytest.raises(ValueError, match="odcink"):
        apply_shocks(
            noise, small_net, model, (SegmentShock("missing", "s3", 21600, 22500, 120),)
        )
    with pytest.raises(ValueError, match="okien"):
        apply_shocks(
            noise, small_net, model, (SegmentShock("s2", "s3", 21601, 22500, 120),)
        )


@pytest.mark.parametrize(
    "args",
    [
        ("s2", "s2", 21600, 22500, 120),
        ("s2", "s3", 22500, 21600, 120),
        ("s2", "s3", 21600, 22500, -1),
        ("s2", "s3", 21600, 22500, float("nan")),
    ],
)
def test_invalid_shock_rejected(args):
    with pytest.raises(ValueError):
        SegmentShock(*args)


def test_pair_shock_preserves_baseline_and_s1(small_net, tmp_path):
    from types import SimpleNamespace

    from krakbus.scenarios.interventions import simulate_pair
    from krakbus.scenarios.protocol import ScenarioProtocol
    from krakbus.sim.params import SimConfig
    from tests.sim.conftest import DATE

    class Bank:
        def draw(self, net, routes, seed):
            return pd.Series(dtype=float)

    inputs = SimpleNamespace(
        networks={DATE: small_net},
        cfg=SimConfig({}, zero_model(), "observed", 0),
        boundary=Bank(),
    )
    shock = SegmentShock("s2", "s3", 21600, 22500, 120)
    p = ScenarioProtocol(
        "s2",
        tmp_path,
        tmp_path,
        "temporal_route",
        ("A", "B"),
        (DATE,),
        "fast",
        404,
        2,
        (
            Variant("baseline"),
            Variant("shock", shocks=(shock,)),
            Variant("zero", shocks=(replace(shock, delay_s=0),)),
        ),
        smoke=True,
    )
    frames = simulate_pair(inputs, p, DATE, 0)

    def delay(v, trip, stop):
        return (
            frames[v].query("trip_id == @trip and stop_id == @stop").arr_delay_s.iloc[0]
        )

    assert delay("shock", "A0", "s2") == 0
    assert delay("shock", "A0", "s3") == 120
    assert delay("shock", "B0", "s3") == 120
    assert delay("shock", "A1", "s3") == 0  # reserve absorbs perturbation
    pd.testing.assert_frame_equal(
        frames["zero"].drop(columns=["variant", "run_id"]),
        frames["baseline"].drop(columns=["variant", "run_id"]),
    )
