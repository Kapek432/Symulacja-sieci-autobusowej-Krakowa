import numpy as np
import pytest

from krakbus.observed.events import index_schedule
from krakbus.sim.fast import run_fast
from krakbus.sim.interactions import (
    InteractionPolicy,
    run_interactions,
    simulate_with_interactions,
)
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.params import SimConfig

from .conftest import DATE, TZ, make_schedule, row, zero_model


def parallel_net(same_vehicle=False):
    trips = [
        ("a", "A", "0", "b1", [("x", "06:00"), ("s", "06:05"), ("z", "06:10")]),
        (
            "b",
            "A" if same_vehicle else "B",
            "0",
            "b1" if same_vehicle else "b2",
            [
                ("x", "06:20" if same_vehicle else "06:01"),
                ("s", "06:25" if same_vehicle else "06:06"),
                ("z", "06:30" if same_vehicle else "06:11"),
            ],
        ),
    ]
    return build_network(index_schedule(make_schedule(trips)), DATE, TZ)


def test_zero_interactions_preserve_legacy_delays_even_when_clock_is_clamped():
    net = parallel_net()
    model = zero_model()
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = -500
    selected = select_trips(net, None)
    expected = run_fast(net, selected, noise, model, {})
    result = run_interactions(
        net, selected, noise, model, {}, InteractionPolicy("stop", 20.0, 0.0)
    )
    assert np.array_equal(result.arrival_delay, expected)
    assert np.array_equal(result.departure_delay, expected)
    assert result.clock_clamps > 0


def test_only_stop_gamma_propagates_between_different_lines():
    net = parallel_net()
    model = zero_model(gamma=0.5)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = 30
    selected = select_trips(net, None)
    route = run_interactions(
        net, selected, noise, model, {}, InteractionPolicy("route", 0.0, 0.0)
    )
    stop = run_interactions(
        net, selected, noise, model, {}, InteractionPolicy("stop", 0.0, 0.0)
    )
    assert route.arrival_delay[row(net, "b", "z")] == 0
    assert stop.arrival_delay[row(net, "b", "z")] == -15
    assert stop.arrival_delay[row(net, "a", "z")] == 30


def test_same_vehicle_does_not_feed_back_into_itself_on_the_next_trip():
    net = parallel_net(same_vehicle=True)
    model = zero_model(gamma=0.5)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = 30
    result = run_interactions(
        net,
        select_trips(net, None),
        noise,
        model,
        {},
        InteractionPolicy("stop", 0.0, 0.0),
    )
    assert result.arrival_delay[row(net, "b", "z")] == 0


def test_queue_delays_departure_then_next_arrival_and_requires_simpy():
    net = parallel_net()
    cfg = SimConfig({}, zero_model(), "delta", 0)
    policy = InteractionPolicy("stop", 90.0, 0.5)
    events, metadata = simulate_with_interactions(net, cfg, None, 0, None, policy)
    b = events.loc[events.trip_id.eq("b")].set_index("stop_id")
    assert b.loc["s", "arr_delay_s"] == 0
    assert b.loc["s", "dep_delay_s"] == 15
    assert b.loc["s", "dep_ts"] - b.loc["s", "arr_ts"] == 15
    assert b.loc["z", "arr_delay_s"] == 15
    assert metadata["queued_stops"] == 1
    with pytest.raises(ValueError, match="SimPy"):
        simulate_with_interactions(net, cfg, None, 0, None, policy, engine="fast")
    with pytest.raises(ValueError):
        InteractionPolicy("all", 20.0, 0.5)
    with pytest.raises(ValueError):
        InteractionPolicy("stop", 20.0, 2.0)


def test_negative_nominal_time_cannot_move_a_future_arrival_before_past_events():
    trips = [
        ("a", "A", "0", "b1", [("x", "06:00"), ("s", "06:05"), ("z", "06:10")]),
        ("b", "B", "0", "b2", [("x", "06:06"), ("s", "06:11"), ("z", "06:16")]),
    ]
    net = build_network(index_schedule(make_schedule(trips)), DATE, TZ)
    model = zero_model(gamma=0.5)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "b", "x")] = -1000
    result = run_interactions(
        net,
        select_trips(net, None),
        noise,
        model,
        {},
        InteractionPolicy("stop", 0.0, 0.0),
    )
    assert result.arrival_delay[row(net, "a", "s")] == 0
    assert result.arrival_clock[row(net, "b", "s")] == 6 * 3600 + 6 * 60
    assert result.arrival_delay[row(net, "b", "z")] == -1150
