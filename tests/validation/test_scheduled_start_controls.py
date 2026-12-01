"""Kontrola izoluje zmianę reguły i wymusza jawne odtworzenie starego modelu."""

import importlib.util
from dataclasses import replace
from pathlib import Path

import numpy as np

from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_control_reuses_noise_but_explicitly_disables_old_start_rule():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/network_experiments/evaluate_scheduled_start_controls.py"
    )
    spec = importlib.util.spec_from_file_location("scheduled_start_controls", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    model = zero_model(min_travel_s=1.0)
    model = replace(model, loop=replace(model.loop, delta_mean_s=-30.0))
    results = dict(module.control_delays(net, model, 7))
    assert set(results) == {"legacy", "rule_only"}
    assert model.not_before_schedule is True
    np.testing.assert_array_equal(results["legacy"][[0, 3]], [-30.0, -30.0])
    np.testing.assert_array_equal(results["rule_only"][[0, 3]], [0.0, 0.0])
    np.testing.assert_allclose(results["rule_only"] - results["legacy"], 30.0)
