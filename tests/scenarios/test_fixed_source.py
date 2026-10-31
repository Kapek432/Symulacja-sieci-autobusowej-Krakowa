from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.fixed_source import fixed_forcing, fixed_pair, inject_fixed
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.shocks import shock_exposure
from krakbus.sim.model import base_increments
from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def fixture():
    net = operational_net(starts=(24600, 26400, 28000), blocks=["a", "a", "b"])
    net.trips.loc["T2", "route_id"] = "B"
    model = zero_model(
        min_travel_s=1, drift_s_per_min={"szczyt_rano": 12.0, "poza": -5.0}
    )
    variants = {m: materialize_reserve(net, model, m)[0] for m in [0.25, 1, 2]}
    noise = draw_noise(variants[2], model, 17)
    noise = replace(
        noise, u=np.arange(noise.u.size, dtype=float).reshape(noise.u.shape)
    )
    keys = shock_exposure(variants[1], (SegmentShock("s0", "s1", 25200, 27000, 300),))
    raw = {
        "affected_threshold_s": 30,
        "sensitivity_thresholds_s": [10, 60],
        "metric_horizon_s": [25200, 27000],
    }
    return net, model, variants, noise, keys, raw


def test_frozen_forcing_and_keys_ignore_changed_clock_without_mutating_noise():
    net, model, variants, noise, keys, raw = fixture()
    original = noise.eta.copy()
    baseline = base_increments(variants[1], noise, model)
    for target in variants.values():
        frozen = fixed_forcing(variants[1], target, noise, model)
        np.testing.assert_allclose(
            base_increments(target, frozen, model), baseline, atol=1e-6, rtol=0
        )
        changed = inject_fixed(target, frozen, keys, 300)
        delta = base_increments(target, changed, model) - base_increments(
            target, frozen, model
        )
        assert np.flatnonzero(delta).tolist() == [3]
        assert delta[3] == 300
        result = fixed_pair(net, target, model, frozen, None, ["A", "B"], keys, raw)
        assert result["chronology.parquet"].direct_courses.eq(1).all()
        assert (
            result["chronology.parquet"]
            .query("amplitude_s==300")
            .nominal_dose_s.iloc[0]
            == 300
        )
        assert result["metrics.parquet"].n.eq(1).all()
    assert variants[2].trips.loc["T1", "start_s"] > 27000
    np.testing.assert_array_equal(noise.eta, original)


def test_forcing_refuses_different_keys_or_travel():
    _, model, variants, noise, _, _ = fixture()
    for bad in [
        replace(variants[2], stop_times=variants[2].stop_times.iloc[::-1]),
        replace(variants[2], stop_times=variants[2].stop_times.assign(t_s=10)),
    ]:
        with pytest.raises(ValueError, match="kluczy"):
            fixed_forcing(variants[1], bad, noise, model)


@pytest.mark.parametrize("mode", ["duplicate", "missing", "terminal", "amplitude"])
def test_invalid_injection_refused(mode):
    _, _, variants, noise, keys, _ = fixture()
    amplitude = 300
    if mode == "duplicate":
        keys = pd.concat([keys, keys], ignore_index=True)
    if mode == "missing":
        keys = keys.assign(trip_id="missing")
    if mode == "terminal":
        keys = keys.assign(stop_sequence=3)
    if mode == "amplitude":
        amplitude = np.nan
    with pytest.raises(ValueError):
        inject_fixed(variants[1], noise, keys, amplitude)


def test_zero_sources_and_floor_reduced_effective_dose():
    net, model, variants, noise, keys, raw = fixture()
    for target in variants.values():
        frozen = fixed_forcing(variants[1], target, noise, model)
        # Przed ograniczeniem jazda 60-500 s, po +300 nadal poniżej minimum.
        frozen = replace(frozen, eta=frozen.eta - 500)
        result = fixed_pair(net, target, model, frozen, None, ["A", "B"], keys, raw)
        assert (
            result["chronology.parquet"]
            .query("amplitude_s==300")
            .effective_dose_s.iloc[0]
            == 0
        )
        empty = fixed_pair(
            net, target, model, frozen, None, ["A", "B"], keys.iloc[:0], raw
        )
        assert empty["chronology.parquet"].nominal_dose_s.eq(0).all()
