"""Wspólny kontrakt początku kursu, niezależnie od silnika DES."""

from dataclasses import replace

import numpy as np
import pytest

from krakbus.sim.chronological import run_chronological
from krakbus.sim.chronological_interactions import run_chronological_interactions
from krakbus.sim.engine import run_simpy
from krakbus.sim.fast import run_fast
from krakbus.sim.interactions import InteractionPolicy, run_interactions
from krakbus.sim.model import base_increments
from krakbus.sim.noise import draw_noise
from krakbus.sim.operational import run_operational
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net

ENGINES = [
    "fast",
    "simpy",
    "chronological",
    "operational",
    "interactions",
    "chronological_interactions",
]


def execute(engine, net, model, noise, selected, starts):
    if engine == "fast":
        return run_fast(net, selected, noise, model, starts)
    if engine == "simpy":
        return run_simpy(net, selected, noise, model, starts)
    if engine == "chronological":
        return run_chronological(net, selected, noise, model, starts)
    if engine == "operational":
        return run_operational(net, selected, noise, model, starts).dep_delay_s
    if engine == "interactions":
        return run_interactions(
            net, selected, noise, model, starts, InteractionPolicy("route")
        ).departure_delay
    return run_chronological_interactions(
        net,
        selected,
        base_increments(net, noise, model),
        noise.delta,
        model,
        starts,
        "route",
    ).departure_delay


@pytest.mark.parametrize("engine", ENGINES)
@pytest.mark.parametrize("boundary", [False, True])
def test_every_trip_waits_until_its_scheduled_start_but_interior_does_not(
    engine, boundary
):
    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17),
        delta=np.array([-30.0, -30.0]),
        eta=np.array([-10.0, 0.0, 0.0, -10.0, 0.0, 0.0]),
    )
    selected = np.array([1]) if boundary else np.arange(2)
    result = execute(
        engine, net, model, noise, selected, {1: -50.0} if boundary else {}
    )
    first = net.trips.row_start.iloc[selected].to_numpy(int)
    np.testing.assert_array_equal(result[first], 0.0)
    np.testing.assert_allclose(result[first + 1], -10.0, atol=1e-6)


@pytest.mark.parametrize("engine", ENGINES)
def test_scheduled_start_keeps_late_predecessor_and_first_dwell(engine):
    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    net.stop_times.loc[3, "arr_s"] = 25700.0
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17),
        delta=np.array([-30.0, -30.0]),
        eta=np.array([900.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    )
    result = execute(engine, net, model, noise, np.arange(2), {})
    assert result[3] > 0
    previous_arrival = net.stop_times.arr_s.iloc[2] + result[2]
    arrival = net.stop_times.arr_s.iloc[3] + result[3]
    departure = net.stop_times.dep_s.iloc[3] + result[3]
    assert arrival >= previous_arrival
    assert departure >= previous_arrival + 100


@pytest.mark.parametrize("engine", ENGINES)
def test_historical_early_start_requires_explicit_model_flag(engine):
    net = operational_net(starts=(25200,))
    model = zero_model(min_travel_s=1.0, not_before_schedule=False)
    noise = replace(draw_noise(net, model, 17), delta=np.array([-30.0]))
    result = execute(engine, net, model, noise, np.array([0]), {})
    assert result[0] == -30.0


@pytest.mark.parametrize("flag", [True, False])
def test_start_policy_is_serialized_and_selects_a_distinct_variant(tmp_path, flag):
    from dataclasses import asdict

    import yaml

    from krakbus.sim.params import SimConfig, load_sim_config

    model = zero_model(min_travel_s=1.0, not_before_schedule=flag)
    raw = asdict(SimConfig({}, model, "delta", 0))
    raw["periods"] = raw["model"].pop("periods")
    path = tmp_path / "sim.yaml"
    path.write_text(yaml.safe_dump(raw))
    loaded = load_sim_config(path)
    assert loaded.model.not_before_schedule is flag
    assert ("scheduled-start-v2" in loaded.model.variant) is flag
    del raw["model"]["not_before_schedule"]
    path.write_text(yaml.safe_dump(raw))
    assert load_sim_config(path).model.not_before_schedule is True


@pytest.mark.parametrize("value", ["false", 0, None])
def test_start_policy_rejects_ambiguous_values(value):
    with pytest.raises(ValueError, match="not_before_schedule"):
        zero_model(not_before_schedule=value)
