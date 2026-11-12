from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.sim.noise import draw_noise
from krakbus.sim.operational import run_operational
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_chronological_kernel_matches_operational_including_first_dwell():
    from krakbus.sim.chronological import run_chronological

    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    net.stop_times.loc[3, "arr_s"] = 25700
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17), eta=np.array([500.0, -100.0, 0.0, -100.0, 0.0, 0.0])
    )
    result = run_chronological(net, np.arange(2), noise, model, {})
    reference = run_operational(net, np.arange(2), noise, model, {})
    np.testing.assert_allclose(result, reference.arr_delay_s, atol=1e-6, rtol=0)
    actual = net.stop_times.arr_s.to_numpy() + result
    assert actual[3] >= actual[2]
    assert net.stop_times.dep_s.iloc[3] + result[3] >= actual[2] + 60
    assert actual[1] >= net.stop_times.dep_s.iloc[0] + result[0] + 1


def test_original_layover_is_required_and_never_silently_scaled():
    from krakbus.sim.chronological import run_chronological

    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(net, model, 17)
    bad = replace(net, trips=net.trips.assign(layover_in_s=net.trips.layover_in_s * 2))
    with pytest.raises(ValueError, match="zapas|rozkład"):
        run_chronological(bad, np.arange(2), noise, model, {})


def test_cut_predecessor_boundary_respects_vehicle_availability():
    from krakbus.sim.chronological import chronological_boundary

    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    net.stop_times.loc[3, "arr_s"] = 25700
    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(net, model, 17)
    # Poprzednik kończy dopiero o 26020. Cały postój początkowy100s pozostaje.
    starts = chronological_boundary(
        net, np.array([1]), noise, model, pd.Series({"T0": 700.0})
    )
    assert starts[1] == 320.0


def test_chronology_kernel_refuses_missing_minimum_and_interactions():
    from krakbus.sim.chronological import run_chronological

    net = operational_net(starts=(25200,))
    for model in [zero_model(), replace(zero_model(min_travel_s=1.0), gamma=0.1)]:
        with pytest.raises(ValueError, match="chronolog|gamma"):
            run_chronological(net, np.array([0]), draw_noise(net, model, 17), model, {})


def test_nonfinite_unselected_noise_refused_before_global_prefix_sum():
    from krakbus.sim.chronological import run_chronological

    net = operational_net(starts=(25200, 25800))
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17), eta=np.array([np.nan, 0.0, 0.0, 0.0, 0.0, 0.0])
    )
    with pytest.raises(ValueError, match="przyrost"):
        run_chronological(net, np.array([1]), noise, model, {})


def test_no_early_start_is_optional_and_only_holds_trip_starts():
    from krakbus.sim.chronological import run_chronological

    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17),
        delta=np.array([-120.0, -120.0]),
        eta=np.array([0.0, 0.0, 0.0, -100.0, 0.0, 0.0]),
    )
    legacy = run_chronological(
        net, np.arange(2), noise, model, {}, not_before_schedule=False
    )
    held = run_chronological(
        net, np.arange(2), noise, model, {}, not_before_schedule=True
    )
    assert legacy[0] == -120
    np.testing.assert_array_equal(held[[0, 3]], [0.0, 0.0])
    assert held[4] < 0


def test_no_early_start_preserves_late_vehicle_availability():
    from krakbus.sim.chronological import run_chronological

    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17),
        delta=np.array([-120.0, -120.0]),
        eta=np.array([900.0, 0.0, 0.0, 0.0, 0.0, 0.0]),
    )
    held = run_chronological(
        net, np.arange(2), noise, model, {}, not_before_schedule=True
    )
    assert held[3] > 0
    assert net.stop_times.dep_s.iloc[3] + held[3] >= (
        net.stop_times.arr_s.iloc[2] + held[2] + 60
    )
