import importlib.util
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.sim.params import RouteParams
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def tool(name="tail_301"):
    path = Path(__file__).resolve().parents[2] / f"tools/m6/{name}.py"
    spec = importlib.util.spec_from_file_location("tail_301", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_complete_block_selection_keeps_other_line_predecessor():
    module = tool()
    net = operational_net(starts=(18000, 18600, 19200), blocks=["b", "b", "c"])
    net.trips["route_id"] = ["other", "301", "other"]
    model = zero_model(min_travel_s=1.0, not_before_schedule=True)
    noise = replace(
        draw_noise(net, model, 21), eta=np.array([800.0, 0, 0, 0, 0, 0, 0, 0, 0])
    )
    selected = module.complete_blocks(net, model, "301")
    assert selected.tolist() == [0, 1]
    subset = run_chronological(net, selected, noise, model, {})
    full = run_chronological(net, np.arange(3), noise, model, {})
    np.testing.assert_array_equal(subset[3:6], full[3:6])
    assert subset[3] > 0
    with pytest.raises(ValueError, match="gamma"):
        module.complete_blocks(net, replace(model, gamma=0.1), "301")


def test_tail_warm_start_changes_only_df_and_other_route_noise_is_identical():
    module = tool()
    net = operational_net(starts=(18000, 18600), blocks=["b", "b"])
    net.trips["route_id"] = ["301", "other"]
    model = zero_model(min_travel_s=1.0, not_before_schedule=True)
    local = RouteParams(
        model.drift_s_per_min, replace(model.eta, df=2.12, scale_s=38), model.loop
    )
    model = replace(model, routes={"301": local})
    # Parametry konfiguracji są dataclass; używamy rzeczywistego SimConfig.
    from krakbus.sim.params import load_sim_config

    config = replace(load_sim_config(), model=model)
    candidate = module.warm_start(config, "301", 5.0)
    assert candidate.model.routes["301"] == replace(
        local, eta=replace(local.eta, df=5.0)
    )
    before, after = draw_noise(net, model, 21), draw_noise(net, candidate.model, 21)
    np.testing.assert_array_equal(before.eta[3:], after.eta[3:])
    np.testing.assert_array_equal(before.u, after.u)
    np.testing.assert_array_equal(before.delta, after.delta)


def test_projected_forecast_keeps_full_network_random_numbers_and_actual_blocks():
    module = tool("tail_301_fast")
    net = operational_net(starts=(18000, 18600, 19200), blocks=["b", "b", "c"])
    net.trips["route_id"] = ["other", "301", "outside"]
    model = zero_model(min_travel_s=1.0, not_before_schedule=True)
    local = RouteParams(
        model.drift_s_per_min, replace(model.eta, df=2.2, scale_s=38), model.loop
    )
    model = replace(
        model,
        routes={r: local for r in ["301", "other", "outside"]},
        u=replace(model.u, sigma_s=10),
        day_effect_sd_s=2,
    )
    projected, positions = module.project_blocks(net, np.array([0, 1]))
    expected = run_chronological(
        net, np.arange(3), draw_noise(net, model, 21), model, {}
    )
    actual, eta = module.projected_forecast(net, projected, positions, model, 21)
    np.testing.assert_allclose(actual[:6], expected[:6], atol=1e-6, rtol=0)
    np.testing.assert_array_equal(eta, draw_noise(net, model, 21).eta[:6])
    assert np.isnan(actual[6:]).all()
