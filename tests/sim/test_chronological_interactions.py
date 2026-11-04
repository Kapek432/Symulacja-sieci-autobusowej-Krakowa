from dataclasses import replace

import numpy as np
import pytest

from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.chronological_interactions import run_chronological_interactions
from krakbus.sim.interactions import InteractionPolicy, run_interactions
from krakbus.sim.model import base_increments
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise

from .conftest import row, zero_model
from .test_interactions import parallel_net


@pytest.mark.parametrize("scope", ["route", "stop"])
@pytest.mark.parametrize("routes", [None, ["A"]])
def test_zero_gamma_matches_chronological_with_full_dwell_and_cut_boundary(
    small_net, scope, routes
):
    net = small_net
    st = net.stop_times.copy()
    # Zachowujemy t_s, wydłużając postój kosztem poprzedzającej jazdy.
    j = row(net, "A0", "s2")
    st.loc[j, "arr_s"] -= 15
    st.loc[j - 1, "t_s"] -= 15
    net = replace(net, stop_times=st)
    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(net, model, 1)
    noise.eta[j] = -1000
    selected = select_trips(net, routes)
    starts = chronological_boundary(net, selected, noise, model, None)
    ref = run_chronological(net, selected, noise, model, starts)
    result = run_chronological_interactions(
        net,
        selected,
        base_increments(net, noise, model),
        noise.delta,
        model,
        starts,
        scope,
    )
    np.testing.assert_allclose(result.arrival_delay, ref, atol=1e-6, rtol=0)
    assert result.departure_clock[j] - result.arrival_clock[j] == 15
    assert result.arrival_clock[j + 1] - result.departure_clock[j] == 1
    assert result.clock_clamps == 0


def test_corrected_gamma_agrees_with_legacy_when_legacy_is_physical():
    net = parallel_net()
    model = zero_model(gamma=0.5, min_travel_s=1.0)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = 30
    selected = select_trips(net, None)
    for scope in ["route", "stop"]:
        expected = run_interactions(
            net, selected, noise, model, {}, InteractionPolicy(scope)
        )
        got = run_chronological_interactions(
            net,
            selected,
            base_increments(net, noise, model),
            noise.delta,
            model,
            {},
            scope,
        )
        np.testing.assert_allclose(
            got.arrival_delay, expected.arrival_delay, atol=1e-6, rtol=0
        )
    assert got.arrival_delay[row(net, "b", "z")] == -15


def test_own_vehicle_not_an_interaction_and_negative_gamma_rejected():
    net = parallel_net(same_vehicle=True)
    model = zero_model(gamma=0.5, min_travel_s=1.0)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = 30
    result = run_chronological_interactions(
        net,
        select_trips(net, None),
        base_increments(net, noise, model),
        noise.delta,
        model,
        {},
        "stop",
    )
    assert result.arrival_delay[row(net, "b", "z")] == 0
    with pytest.raises(ValueError):
        run_chronological_interactions(
            net,
            select_trips(net, None),
            base_increments(net, noise, model),
            noise.delta,
            replace(model, gamma=-1),
            {},
            "stop",
        )


def test_domain_limit_rejects_entire_process_without_clipping():
    from krakbus.sim.chronological_interactions import InteractionDomainError

    net = parallel_net()
    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(net, model, 0)
    noise.eta[row(net, "a", "x")] = 100
    with pytest.raises(InteractionDomainError) as caught:
        run_chronological_interactions(
            net,
            select_trips(net, None),
            base_increments(net, noise, model),
            noise.delta,
            model,
            {},
            "route",
            max_delay_s=50,
        )
    assert caught.value.delay_s == 100


def test_bank_boundary_preserves_turnaround_and_vehicle_availability(small_net):
    import pandas as pd

    net = small_net
    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(net, model, 0)
    selected = select_trips(net, ["A"])
    ends = pd.Series({"B1": 500.0})
    starts = chronological_boundary(net, selected, noise, model, ends)
    result = run_chronological_interactions(
        net,
        selected,
        base_increments(net, noise, model),
        noise.delta,
        model,
        starts,
        "route",
    )
    first = row(net, "A2", "s1")
    available = net.trips.loc["B1", "end_s"] + 500
    assert result.arrival_clock[first] >= available
    assert result.departure_clock[first] >= available + 60
    np.testing.assert_allclose(
        result.arrival_delay,
        run_chronological(net, selected, noise, model, starts),
        atol=1e-6,
        rtol=0,
    )
