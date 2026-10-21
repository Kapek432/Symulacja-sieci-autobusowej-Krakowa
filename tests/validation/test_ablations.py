from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.sim.noise import Noise
from krakbus.validation.ablations import (
    estimate_day_effect,
    remap_noise,
    transform_network,
    transform_noise,
)
from krakbus.validation.inputs import load_inputs
from krakbus.validation.predict import predict_des
from krakbus.validation.protocol import load_protocol


def setup(workspace):
    snapshot, registry, config = workspace
    p = load_protocol(config)
    return load_inputs(snapshot, registry, p), p


def test_without_chains_cuts_all(workspace):
    inputs, _ = setup(workspace)
    net = inputs.networks["2026-10-14"]
    cut = transform_network(net, "no_chains")
    assert cut.trips.prev_trip.isna().all()
    assert cut.trips.block_key.nunique() == len(cut.trips)
    assert net.trips.prev_trip.notna().sum() == 2


def test_cross_route_cut_keeps_same_route(workspace):
    inputs, _ = setup(workspace)
    net = inputs.networks["2026-10-14"]
    cut = transform_network(net, "no_cross_route_blocks")
    assert cut.trips.loc["A1", "prev_trip"] == "A0"
    assert pd.isna(cut.trips.loc["A2", "prev_trip"])
    assert cut.trips.loc["A1", "block_key"] == cut.trips.loc["A0", "block_key"]
    assert cut.trips.loc["A2", "block_key"] != cut.trips.loc["B1", "block_key"]


def test_ablation_keeps_other_noise():
    noise = Noise(
        7.0, np.array([10.0, 20.0]), np.array([3.0, 4.0]), np.array([[5.0, 6.0]])
    )
    result = transform_noise(noise, "no_u")
    assert result.e_d == 7.0
    np.testing.assert_array_equal(result.delta, [10.0, 20.0])
    np.testing.assert_array_equal(result.eta, [3.0, 4.0])
    np.testing.assert_array_equal(result.u, [[0.0, 0.0]])
    assert transform_noise(noise, "no_day_effect").e_d == 0.0
    assert noise.u[0, 0] == 5.0


def test_row_permutation_preserves_noise_by_key(workspace):
    inputs, _ = setup(workspace)
    net = inputs.networks["2026-10-14"]
    noise = Noise(
        7.0,
        np.arange(len(net.trips), dtype=float),
        np.arange(len(net.stop_times), dtype=float) + 100,
        np.arange(len(net.segments) * 2, dtype=float).reshape(-1, 2),
    )
    target = replace(
        net,
        trips=net.trips.iloc[::-1],
        stop_times=net.stop_times.sample(frac=1, random_state=3).reset_index(drop=True),
    )
    mapped = remap_noise(noise, net, target)
    key = target.stop_times.trip_id.eq("A0") & target.stop_times.stop_sequence.eq(1)
    assert mapped.eta[key.to_numpy()].tolist() == [100.0]
    assert mapped.delta[target.trips.index.get_loc("B1")] == 3.0
    np.testing.assert_array_equal(mapped.u, noise.u)


def test_gamma_zero_ablation_is_identity(workspace):
    inputs, p = setup(workspace)
    base = predict_des(inputs, p, variant="m3")
    ablated = predict_des(inputs, p, variant="no_interactions")
    pd.testing.assert_frame_equal(
        base.drop(columns="variant"), ablated.drop(columns="variant")
    )


def test_day_effect_override_is_conditional(workspace):
    inputs, p = setup(workspace)
    cfg, _ = inputs.registry.resolve(p.routes)
    observed = inputs.observed.copy()
    observed["arr_delay_s"] = observed.groupby("trip_id", sort=False).cumcount() * 5.0
    observed["dep_delay_s"] = observed.arr_delay_s
    estimates = estimate_day_effect(cfg, inputs.plan, observed)
    assert estimates.e_d_s.tolist() == [5.0]
    assert estimates.conditional.tolist() == [True]
    inputs.observed = observed
    result = predict_des(inputs, p, variant="m3_known_day")
    assert result.conditional.all()
    assert result.e_d_s.eq(5.0).all()
