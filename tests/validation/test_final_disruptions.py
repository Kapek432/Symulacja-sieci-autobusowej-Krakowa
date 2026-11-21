"""Sparowane zakłócenia końcowe zachowują obiegi i nie dotykają innych pojazdów."""

import importlib.util
from pathlib import Path

from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_final_disruption_uses_actual_exposure_and_propagates_only_in_block(
    monkeypatch,
):
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/run_final_disruptions.py"
    )
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_disruptions", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    net = operational_net(starts=(61000, 61300, 61500), blocks=["b", "b", "other"])
    model = zero_model(min_travel_s=1.0, not_before_schedule=True)
    locations = [{"id": "P1", "from_stop": "s0", "to_stop": "s1"}]
    cases = module.prepare_cases(net, locations, [0, 300])
    rows = module.run_seed(net, model, cases, seed=60101, verify_kernel=True)
    zero, shock = rows
    assert zero["direct_trips"] == zero["downstream_trips"] == 0
    assert zero["terminal_extra_s"] == 0
    assert shock["exposed_trips"] == 1
    assert shock["direct_trips"] == 1
    assert shock["downstream_trips"] == 1
    assert shock["affected_routes"] == 1
    assert shock["terminal_extra_s"] == 480
    assert shock["seed"] == 60101
