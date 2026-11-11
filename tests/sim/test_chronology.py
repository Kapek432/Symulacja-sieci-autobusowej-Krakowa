"""Chronologia jest częścią dynamiki, a nie naprawą timestampów eksportu."""

import numpy as np
import pytest

from krakbus.sim.engine import run_simpy
from krakbus.sim.fast import run_fast
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events

from .conftest import row, zero_model


@pytest.mark.parametrize("engine", [run_simpy, run_fast])
def test_floor_changes_next_stops_and_loop(small_net, engine):
    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(small_net, model, 0)
    noise.eta[row(small_net, "A0", "s1")] = -1000
    noise.eta[row(small_net, "A0", "s3")] = 1000
    sel = select_trips(small_net, ["A"])
    delay = engine(small_net, sel, noise, model, {})
    assert delay[row(small_net, "A0", "s2")] == -299
    assert delay[row(small_net, "A0", "s4")] == 701
    assert delay[row(small_net, "A1", "s4")] == 461
    assert np.isnan(delay[row(small_net, "B0", "x1")])
    ev = to_events(small_net, sel, delay, "test", 0)
    for _, trip in ev.groupby("trip_id", sort=False):
        assert (trip.arr_ts.to_numpy()[1:] - trip.dep_ts.to_numpy()[:-1] >= 1).all()


@pytest.mark.parametrize("engine", [run_simpy, run_fast])
def test_legacy_keeps_original_negative_increment(small_net, engine):
    model = zero_model()
    noise = draw_noise(small_net, model, 0)
    noise.eta[row(small_net, "A0", "s1")] = -1000
    delay = engine(small_net, select_trips(small_net, ["A"]), noise, model, {})
    assert delay[row(small_net, "A0", "s2")] == -1000


@pytest.mark.parametrize("value", [0, -1, float("nan"), float("inf")])
def test_floor_must_be_positive_and_finite(value):
    with pytest.raises(ValueError, match="min_travel_s"):
        zero_model(min_travel_s=value)


@pytest.mark.parametrize("engine", [run_simpy, run_fast])
def test_floor_counts_from_departure_after_dwell(small_net, engine):
    j = row(small_net, "A0", "s1")
    small_net.stop_times.loc[j, "dep_s"] += 30
    small_net.stop_times.loc[j, "t_s"] -= 30
    model = zero_model(min_travel_s=1)
    noise = draw_noise(small_net, model, 0)
    noise.eta[j] = -1000
    delay = engine(small_net, select_trips(small_net, ["A"]), noise, model, {})
    assert delay[row(small_net, "A0", "s2")] == -269


def test_floor_applies_after_gamma_and_in_interaction_engine(small_net):
    from krakbus.sim.interactions import InteractionPolicy, run_interactions

    model = zero_model(min_travel_s=1, gamma=1)
    noise = draw_noise(small_net, model, 0)
    noise.eta[row(small_net, "A0", "s1")] = 1000
    sel = select_trips(small_net, ["A"])
    delay = run_simpy(small_net, sel, noise, model, {})
    # A2 catches up with A0 at s2: gamma=-1000, limited to -299.
    assert delay[row(small_net, "A2", "s3")] == -299
    # Separate stop interaction scenario: a negative shock must not make the
    # process clock diverge from the delays written to events.
    from .test_interactions import parallel_net

    net = parallel_net()
    model = zero_model(min_travel_s=1)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = -1000
    result = run_interactions(
        net, select_trips(net, None), noise, model, {}, InteractionPolicy("stop", 0, 0)
    )
    assert result.arrival_delay[row(net, "a", "s")] == -299
    expected = run_fast(net, select_trips(net, None), noise, model, {})
    np.testing.assert_allclose(result.arrival_delay, expected)
    assert result.clock_clamps == 0
    np.testing.assert_allclose(
        result.arrival_clock, net.stop_times.arr_s + result.arrival_delay
    )


def test_run_records_variant_and_floor(small_net):
    from krakbus.sim.params import SimConfig
    from krakbus.sim.run import simulate

    for minimum, variant in [(None, "legacy"), (1, "chronological-v1")]:
        cfg = SimConfig({}, zero_model(min_travel_s=minimum), "delta", 0)
        _, meta = simulate(small_net, cfg, ["A"], "test", 0, "simpy", None)
        assert meta["model_variant"] == variant + "-scheduled-start-v2"
        assert meta["model"]["not_before_schedule"] is True
        assert meta["model"]["min_travel_s"] == minimum
