from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.sim.noise import Noise, draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_eta_factor_changes_only_selected_rows():
    from krakbus.scenarios.priority import apply_priority

    noise = Noise(2.0, np.array([5.0]), np.array([-8.0, 4.0, 10.0]), np.array([[7.0]]))
    changed = apply_priority(
        noise, pd.DataFrame({"eligible": [True, True, False]}), 0.5
    )
    np.testing.assert_array_equal(changed.eta, [-4.0, 2.0, 10.0])
    np.testing.assert_array_equal(noise.eta, [-8.0, 4.0, 10.0])
    np.testing.assert_array_equal(changed.delta, noise.delta)
    np.testing.assert_array_equal(changed.u, noise.u)
    assert changed.e_d == noise.e_d


def test_identity_exact_and_input_immutable():
    from krakbus.scenarios.priority import apply_priority

    noise = Noise(0.0, np.zeros(1), np.array([-8.0, 4.0, 10.0]), np.zeros((1, 1)))
    out = apply_priority(noise, pd.DataFrame({"eligible": [True, True, False]}), 1.0)
    np.testing.assert_array_equal(noise.eta, out.eta)
    out.eta[0] = 99.0
    assert noise.eta[0] == -8.0


def test_priority_masks_direction_time_and_terminal():
    from krakbus.scenarios.priority import prepare_priority
    from krakbus.scenarios.protocol import PriorityPolicy, PrioritySegment

    net = operational_net()
    policy = PriorityPolicy((PrioritySegment("A", "0", "s0", "s1"),), 0.5, end_s=18600)
    mask = prepare_priority(net, policy)
    assert mask.eligible.tolist() == [True, False, False, False, False, False]
    with pytest.raises(ValueError):
        prepare_priority(
            net, replace(policy, segments=(PrioritySegment("A", "1", "s0", "s1"),))
        )


def test_chronological_floor_diagnostic():
    from krakbus.scenarios.priority import apply_priority
    from krakbus.sim.operational import run_operational

    net = operational_net(starts=(18000,))
    model = zero_model(min_travel_s=1.0)
    noise = replace(draw_noise(net, model, 1), eta=np.array([-100.0, 0.0, 0.0]))
    base = run_operational(net, np.array([0]), noise, model, {})
    shifted = apply_priority(
        noise, pd.DataFrame({"eligible": [True, False, False]}), 0.5
    )
    changed = run_operational(net, np.array([0]), shifted, model, {})
    assert base.chronology.floor_active.sum() == 1
    assert changed.chronology.floor_active.sum() == 0
    assert base.chronology.travel_s.min() == 1.0
