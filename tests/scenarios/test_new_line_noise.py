"""CRN pozostaje przypisane do kursów, zdarzeń i fizycznych odcinków."""

from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.scenarios.new_line_schedule import assign_added_blocks, build_new_line
from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from tests.scenarios.test_new_line_schedule import inputs
from tests.sim.conftest import zero_model


def case():
    n, d, p = inputs()
    t, l = build_new_line(n, p, d, 900)
    t = assign_added_blocks(t, tuple(l.query("action == 'inserted'").trip_id), 360)
    m = zero_model(min_travel_s=1.0)
    m = replace(m, u=replace(m.u, sigma_s=5, rho=0.5))
    old = draw_noise(n, m, 71)
    bank = extend_base_noise(n, old, t, m, 71, 80000)
    return n, t, m, old, bank


def test_retained_trip_and_event_noise_bitwise_equal():
    n, t, m, old, b = case()
    out = remap_new_line_noise(n, b, t, m, 71, bank_network=t)
    np.testing.assert_array_equal(
        out.delta[t.trips.index.get_indexer(n.trips.index)], old.delta
    )
    keys = lambda x: pd.MultiIndex.from_frame(
        x.stop_times[["trip_id", "stop_sequence"]]
    )
    np.testing.assert_array_equal(out.eta[keys(t).get_indexer(keys(n))], old.eta)


def test_appended_segments_do_not_reindex_original_u():
    n, _t, _m, old, b = case()
    np.testing.assert_array_equal(old.u, b.u[: len(n.segments), : old.u.shape[1]])


def test_extended_horizon_preserves_u_prefix():
    n, t, m, old, b = case()
    long = extend_base_noise(n, old, t, m, 71, 100000)
    np.testing.assert_array_equal(b.u, long.u[:, : b.u.shape[1]])


def test_new_trip_noise_stable_under_reordering():
    n, t, m, _old, b = case()
    a = remap_new_line_noise(n, b, t, m, 71, bank_network=t)
    changed = replace(t, trips=t.trips.iloc[::-1])
    z = remap_new_line_noise(n, b, changed, m, 71, bank_network=t)
    np.testing.assert_array_equal(a.delta, z.delta[::-1])


def test_same_physical_edge_shares_u_between_offers():
    n, t, m, _old, b = case()
    o = remap_new_line_noise(n, b, n, m, 71, bank_network=t)
    np.testing.assert_array_equal(o.u, b.u[: len(n.segments)])


def test_model_sensitivity_keeps_same_base_random_numbers():
    n, t, m, old, b = case()
    out = remap_new_line_noise(
        n, b, t, replace(m, eta=replace(m.eta, scale_s=50)), 71, bank_network=t
    )
    np.testing.assert_array_equal(
        out.delta[t.trips.index.get_indexer(n.trips.index)], old.delta
    )
    np.testing.assert_array_equal(out.u, b.u)


def test_original_trajectories_unchanged_with_added_fleet():
    n, t, m, old, b = case()
    out = remap_new_line_noise(n, b, t, m, 71, bank_network=t)
    a = run_chronological(n, np.arange(len(n.trips)), old, m, {})
    z = run_chronological(t, np.arange(len(t.trips)), out, m, {})
    keys = lambda x: pd.MultiIndex.from_frame(
        x.stop_times[["trip_id", "stop_sequence"]]
    )
    np.testing.assert_allclose(a, z[keys(t).get_indexer(keys(n))], atol=1e-7, rtol=0)
