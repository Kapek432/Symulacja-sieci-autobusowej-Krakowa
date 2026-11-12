from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.fixed_grid import grid_audit, grid_delays, grid_metrics
from krakbus.scenarios.fixed_source import fixed_forcing, inject_fixed
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.shocks import shock_exposure
from krakbus.scenarios.threshold_metrics import measure_effect
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments
from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


@pytest.mark.parametrize("wait", [False, True])
@pytest.mark.parametrize("selected", [np.array([0, 1, 2]), np.array([1, 2])])
def test_matrix_matches_scalar_c3_all_amplitudes_with_dwell_floor_and_bank(
    selected, wait
):
    net = operational_net(starts=(25200, 25800, 26400), blocks=["a", "a", "b"])
    net.stop_times.loc[3, "arr_s"] = 25700
    model = zero_model(
        min_travel_s=1,
        not_before_schedule=wait,
        drift_s_per_min={"szczyt_rano": 12.0, "poza": -5.0},
    )
    variants = {m: materialize_reserve(net, model, m)[0] for m in [0.25, 1, 2]}
    noise = replace(
        draw_noise(variants[2], model, 17),
        eta=np.array([500.0, -500.0, 0.0, -100.0, 80.0, 0.0, 20.0, 0.0, 0.0]),
        delta=np.array([50.0, -30.0, 10.0]),
    )
    keys = shock_exposure(variants[1], (SegmentShock("s0", "s1", 25200, 27000, 300),))
    hit = pd.MultiIndex.from_frame(net.stop_times[["trip_id", "stop_sequence"]]).isin(
        pd.MultiIndex.from_frame(keys[["trip_id", "stop_sequence"]])
    )
    ends = pd.Series({"T0": 900.0})
    amplitudes = [0, 60, 120, 300, 600]
    result, dose = grid_delays(
        net,
        variants,
        selected,
        base_increments(variants[1], noise, model),
        noise.delta,
        ends,
        model,
        hit,
        amplitudes,
    )
    for i, target in enumerate(variants.values()):
        frozen = fixed_forcing(variants[1], target, noise, model)
        for j, amp in enumerate(amplitudes):
            changed = inject_fixed(target, frozen, keys, amp)
            starts = chronological_boundary(target, selected, changed, model, ends)
            scalar = run_chronological(target, selected, changed, model, starts)
            np.testing.assert_allclose(
                result[i, j], scalar, atol=1e-6, rtol=0, equal_nan=True
            )
    if wait:
        assert (
            result[:, :, net.trips.row_start.iloc[selected].to_numpy(int)] >= 0
        ).all()
    roots = set(keys.trip_id) & set(net.trips.iloc[selected].index)
    diag = grid_audit(net, variants, selected, result, roots, model, ends)
    assert diag.negative_travel_count.eq(0).all() and diag.overlapping_trips.eq(0).all()
    assert dose[0] == 0
    raw = {
        "layover_factors": [0.25, 1, 2],
        "shock_delays_s": amplitudes,
        "affected_threshold_s": 30,
        "sensitivity_thresholds_s": [10, 60],
        "metric_horizon_s": [25200, 27000],
    }
    metrics = grid_metrics(net, selected, result, roots, raw)
    for i, m in enumerate(raw["layover_factors"]):
        for j, a in enumerate(amplitudes):
            reference = measure_effect(
                net,
                selected,
                result[i, j],
                result[i, 0],
                roots,
                [10, 30, 60],
                raw["metric_horizon_s"],
            )
            actual = metrics.query("factor==@m and amplitude_s==@a")[
                ["metric", "threshold_s", "value", "n"]
            ].reset_index(drop=True)
            pd.testing.assert_frame_equal(
                actual, reference, check_dtype=False, atol=1e-6, rtol=0
            )


def test_bad_forcing_and_terminal_injection_refused():
    net = operational_net(starts=(25200, 25800), blocks=["a", "a"])
    model = zero_model(min_travel_s=1)
    variants = {1: materialize_reserve(net, model, 1)[0]}
    for inc, hit in [
        (np.full(6, np.nan), np.zeros(6, bool)),
        (np.zeros(6), np.ones(6, bool)),
    ]:
        with pytest.raises(ValueError):
            grid_delays(
                net,
                variants,
                np.array([0, 1]),
                inc,
                np.zeros(2),
                None,
                model,
                hit,
                [0, 300],
            )
