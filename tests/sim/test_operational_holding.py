from dataclasses import replace

import numpy as np
import pytest

from tests.scenarios.test_holding import policy
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def hold(starts=(18000, 18600), delta=(0.0, -30.0), cap=60.0):
    from krakbus.sim.holding import prepare_holding
    from krakbus.sim.noise import draw_noise
    from krakbus.sim.operational import run_operational

    net = operational_net(starts=starts)
    # Historyczna próba izoluje mechanikę holdingu od nowej reguły startu.
    model = zero_model(min_travel_s=1.0, not_before_schedule=False)
    noise = replace(draw_noise(net, model, 1), delta=np.array(delta))
    result = run_operational(
        net,
        np.arange(len(starts)),
        noise,
        model,
        {},
        targets=prepare_holding(net, policy(cap)),
        max_hold_s=cap,
    )
    return net, result


@pytest.mark.parametrize("cap,want", [(0, 0), (30, 30), (60, 30)])
def test_holding_limits_and_separate_arrival_departure(cap, want):
    _net, result = hold(cap=cap)
    assert result.arr_delay_s[4] == -30.0
    assert result.dep_delay_s[4] == -30.0 + want
    assert result.arr_delay_s[5] == -30.0 + want
    assert (
        result.decisions.loc[result.decisions.trip_id.eq("T1"), "hold_s"].iloc[0]
        == want
    )


def test_no_future_information():
    _, result = hold(delta=(1000.0, -30.0))
    row = result.decisions.loc[result.decisions.trip_id.eq("T1")].iloc[0]
    assert row.hold_s == 0 and np.isnan(row.previous_departure_s)


def test_simultaneous_departure_precedes_ready():
    _, result = hold(delta=(0.0, -600.0))
    row = result.decisions.loc[result.decisions.trip_id.eq("T1")].iloc[0]
    assert row.previous_departure_s == 18060.0 and row.hold_s == 60.0


def test_overtaking_during_wait_updates_only_departed_history():
    _, result = hold(
        starts=(18000, 18600, 18900, 19500), delta=(0.0, -100.0, -360.0, -950.0)
    )
    log = result.decisions.set_index("trip_id")
    assert log.loc["T1", "departure_s"] == 18620.0
    assert log.loc["T2", "departure_s"] == 18600.0
    assert log.loc["T3", "previous_actual_trip"] == "T2"
    assert log.loc["T3", "departure_s"] == 18670.0
