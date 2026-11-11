from dataclasses import replace

import numpy as np
import pytest

from krakbus.sim.engine import run_simpy
from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def execute(net, **changes):
    from krakbus.sim.operational import run_operational

    model = zero_model(min_travel_s=1.0)
    noise = draw_noise(net, model, 17)
    if changes:
        noise = replace(noise, **changes)
    sel = np.arange(len(net.trips))
    return run_operational(net, sel, noise, model, {}), run_simpy(
        net, sel, noise, model, {}
    )


def test_zero_policy_matches_chronological_simpy():
    net = operational_net()
    result, legacy = execute(net, eta=np.array([-100.0, 40.0, 0.0, 20.0, -30.0, 0.0]))
    np.testing.assert_allclose(result.arr_delay_s, legacy, atol=1e-6, rtol=0)
    np.testing.assert_array_equal(result.arr_delay_s, result.dep_delay_s)


def test_planned_dwell_and_positive_travel_preserved():
    from krakbus.sim.operational import operational_events

    net = operational_net(offsets=(0, 60, 140), dwell=20.0)
    result, _ = execute(net)
    ev = operational_events(net, np.arange(2), result, "test", 1)
    assert ev.loc[ev.stop_id.eq("s1"), "dep_ts"].sub(
        ev.loc[ev.stop_id.eq("s1"), "arr_ts"]
    ).tolist() == [20.0, 20.0]
    assert result.chronology.min_travel_s.min() >= 1


def test_early_gtfs_start_waits_until_schedule():
    net = operational_net(starts=(0,))
    result, _ = execute(net, delta=np.array([-10.0]))
    assert result.arr_delay_s[0] == 0.0


def test_late_vehicle_propagates_to_next_trip():
    net = operational_net(starts=(18000, 18130), blocks=["b", "b"])
    result, _ = execute(net)
    assert result.arr_delay_s[3] == 50.0
    assert net.stop_times.arr_s.iloc[3] + result.arr_delay_s[3] == 18180.0


def test_invalid_dwell_or_model_refused():
    from krakbus.sim.operational import run_operational

    net = operational_net()
    model = zero_model(min_travel_s=1.0)
    bad = replace(net, stop_times=net.stop_times.assign(dep_s=net.stop_times.arr_s - 1))
    with pytest.raises(ValueError):
        run_operational(bad, np.arange(2), draw_noise(net, model, 1), model, {})
    with pytest.raises(ValueError):
        run_operational(net, np.arange(2), draw_noise(net, model, 1), zero_model(), {})


def test_delayed_block_with_first_stop_dwell_waits_for_vehicle():
    from krakbus.sim.operational import run_operational

    net = operational_net(starts=(18000, 18600), blocks=["b", "b"])
    net.stop_times.loc[3, "arr_s"] = 18500.0
    model = zero_model(min_travel_s=1.0)
    noise = replace(
        draw_noise(net, model, 17), eta=np.array([500.0, 0.0, 0.0, 0.0, 0.0, 0.0])
    )
    result = run_operational(net, np.arange(2), noise, model, {})
    times = result.chronology.set_index(["trip_id", "stop_sequence"])
    assert times.loc[("T0", 3), "arrival_s"] == 18620.0
    assert times.loc[("T1", 1), "arrival_s"] == 18620.0
    assert times.loc[("T1", 1), "departure_s"] == 18720.0
    assert times.loc[("T1", 1), "dwell_s"] == 100.0
