from dataclasses import replace

import numpy as np

from krakbus.sim.boundary import boundary_starts
from krakbus.sim.engine import run_simpy
from krakbus.sim.fast import run_fast
from krakbus.sim.model import base_increments
from krakbus.sim.noise import ar1, draw_noise
from krakbus.sim.params import EtaParams, LoopParams, RouteParams, UParams

from .conftest import pos, row, zero_model


def legacy_noise(net, model, seed):
    rng = np.random.default_rng(seed)
    e_d = float(rng.normal(0.0, model.day_effect_sd_s))
    delta = rng.normal(model.loop.delta_mean_s, model.loop.delta_sd_s, len(net.trips))
    eta = rng.standard_t(model.eta.df, len(net.stop_times)) * model.eta.scale_s
    u = ar1(
        rng,
        len(net.segments),
        int(net.stop_times.dep_s.max() // model.u.window_s) + 1,
        model.u.sigma_s,
        model.u.rho,
    )
    return e_d, delta, eta, u


def test_no_overrides_preserves_legacy_random_draws_bitwise(small_net):
    m = zero_model(
        eta=EtaParams(3.0, 12.0),
        u=UParams("independent", 900, 8.0, 0.7),
        loop=LoopParams(60.0, 20.0, 20.0),
    )
    expected = legacy_noise(small_net, m, 4)
    actual = draw_noise(small_net, m, 4)
    for a, b in zip(expected, [actual.e_d, actual.delta, actual.eta, actual.u]):
        np.testing.assert_array_equal(a, b)


def test_local_eta_change_does_not_change_shared_u_or_other_line(small_net):
    m = zero_model(eta=EtaParams(3.0, 12.0), u=UParams("independent", 900, 8.0, 0.7))
    local = RouteParams(
        m.drift_s_per_min, EtaParams(8.0, 25.0), LoopParams(100.0, 40.0, 15.0)
    )
    override = replace(m, routes={"B": local})
    a, b = draw_noise(small_net, m, 5), draw_noise(small_net, override, 5)
    np.testing.assert_array_equal(a.u, b.u)
    routes = small_net.trips.loc[small_net.stop_times.trip_id].route_id.to_numpy()
    np.testing.assert_array_equal(a.eta[routes == "A"], b.eta[routes == "A"])
    assert not np.array_equal(a.eta[routes == "B"], b.eta[routes == "B"])
    np.testing.assert_array_equal(
        a.delta[small_net.trips.route_id.eq("A")],
        b.delta[small_net.trips.route_id.eq("A")],
    )
    again = draw_noise(small_net, override, 5)
    np.testing.assert_array_equal(b.eta, again.eta)


def test_local_drift_and_next_route_loop_in_both_engines(small_net):
    m = zero_model(
        routes={
            "A": RouteParams(
                {"poza": 6.0, "szczyt_rano": 6.0},
                EtaParams(3.0, 0.0),
                LoopParams(500.0, 0.0, 0.0),
            )
        }
    )
    noise = draw_noise(small_net, m, 1)
    inc = base_increments(small_net, noise, m)
    assert inc[row(small_net, "A0", "s1")] == 30
    assert inc[row(small_net, "B0", "s2")] == 0
    sel = np.arange(len(small_net.trips))
    a, b = (
        run_fast(small_net, sel, noise, m, {}),
        run_simpy(small_net, sel, noise, m, {}),
    )
    np.testing.assert_allclose(a, b, atol=1e-9)
    # A2 po B1: zapas 300 s, l_min linii A=500 s, opóźnienie B1=0.
    assert a[row(small_net, "A2", "s1")] == 200
    starts = boundary_starts(
        small_net,
        np.array([pos(small_net, "A2")]),
        noise,
        m,
        __import__("pandas").Series({"B1": 100.0}),
    )
    assert starts[pos(small_net, "A2")] == 300


def test_route_model_yaml_roundtrip_and_rejects_local_u(tmp_path):
    import json
    from dataclasses import asdict

    import pytest
    import yaml

    from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config

    raw = yaml.safe_load(DEFAULT_SIM_CONFIG.read_text())
    cfg = load_sim_config()
    local = RouteParams(cfg.model.drift_s_per_min, EtaParams(4.0, 10.0), cfg.model.loop)
    raw["model"]["routes"] = {"179": asdict(local)}
    path = tmp_path / "sim.yaml"
    path.write_text(yaml.safe_dump(json.loads(json.dumps(raw))))
    assert load_sim_config(path).model.routes["179"] == local
    raw["model"]["routes"]["179"]["u"] = {"sigma_s": 1}
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="wspólne"):
        load_sim_config(path)


def test_explicit_default_route_params_preserve_noise_and_results(small_net):
    m = zero_model(
        eta=EtaParams(3.0, 12.0),
        u=UParams("independent", 900, 8.0, 0.7),
        loop=LoopParams(60.0, 20.0, 20.0),
    )
    local = RouteParams(m.drift_s_per_min, m.eta, m.loop)
    override = replace(m, routes={"A": local, "B": local})
    a, b = draw_noise(small_net, m, 8), draw_noise(small_net, override, 8)
    for x, y in [(a.delta, b.delta), (a.eta, b.eta), (a.u, b.u)]:
        np.testing.assert_array_equal(x, y)
    sel = np.arange(len(small_net.trips))
    np.testing.assert_array_equal(
        run_fast(small_net, sel, a, m, {}), run_fast(small_net, sel, b, override, {})
    )
