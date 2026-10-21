from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.validation.baselines import fit_baselines, predict_baseline
from krakbus.validation.inputs import load_inputs
from krakbus.validation.protocol import load_protocol


def setup(workspace):
    snapshot, registry, config = workspace
    protocol = load_protocol(config)
    inputs = load_inputs(snapshot, registry, protocol)
    fitted = fit_baselines(inputs.training, inputs.registry.assignments, protocol)
    return inputs, fitted, protocol


def test_schedule_delay_zero(workspace):
    inputs, fitted, protocol = setup(workspace)
    result = predict_baseline(fitted, "schedule", inputs, protocol)
    assert result.arr_delay_s.eq(0).all()
    assert result.dep_delay_s.eq(0).all()
    assert result.route_id.unique().tolist() == ["A"]


def test_training_excludes_loo(workspace):
    inputs, _, protocol = setup(workspace)
    protocol = replace(protocol, model_mode="spatial_loo")
    # The public fitter must enforce the supplied split even if callers pass a valid row.
    leaked = pd.concat([inputs.training, inputs.observed])
    with pytest.raises(ValueError, match="calib"):
        fit_baselines(leaked, inputs.registry.assignments, protocol)


@pytest.mark.parametrize("name", ["ar", "empirical"])
def test_ar_does_not_read_observed_valid(workspace, name):
    inputs, fitted, protocol = setup(workspace)
    first = predict_baseline(fitted, name, inputs, protocol)
    inputs.observed["arr_delay_s"] = 1e6
    second = predict_baseline(fitted, name, inputs, protocol)
    pd.testing.assert_frame_equal(first, second)


def test_constant_ar_is_finite(workspace):
    inputs, fitted, protocol = setup(workspace)
    result = predict_baseline(fitted, "ar", inputs, protocol)
    assert np.isfinite(result.arr_delay_s).all()
    assert result.arr_delay_s.eq(0).all()


def test_departure_only_starts_generate_complete_trajectories(workspace):
    inputs, _, protocol = setup(workspace)
    inputs.training.loc[inputs.training.position.eq(0), "arr_delay_s"] = np.nan
    fitted = fit_baselines(inputs.training, inputs.registry.assignments, protocol)
    result = predict_baseline(fitted, "ar", inputs, protocol)
    assert len(result) == len(inputs.plan) * len(protocol.seeds)
    assert np.isfinite(result.arr_delay_s).all()


def test_empirical_empty_group_uses_recorded_fallback(workspace):
    inputs, fitted, protocol = setup(workspace)
    # min_training_n=30 makes every specific cell too small in this 18-row fixture.
    result = predict_baseline(fitted, "empirical", inputs, protocol)
    outgoing = result.loc[result.stop_sequence.astype(int).ne(1)]
    assert outgoing.fallback.eq("pooled").all()
    assert np.isfinite(result.arr_delay_s).all()


def test_heldout_route_never_enters_fitted_pools(workspace):
    inputs, _, protocol = setup(workspace)
    protocol = replace(protocol, model_mode="spatial_loo")
    heldout = inputs.training.loc[inputs.training.route_id.eq("A")].assign(
        route_id="X", trip_id=lambda f: "heldout-" + f.trip_id, arr_delay_s=9999.0
    )
    fitted = fit_baselines(
        pd.concat([inputs.training, heldout]), inputs.registry.assignments, protocol
    )
    assert "X" not in set(fitted["increments"].route_id)
    assert "X" not in set(fitted["starts"].route_id)


def test_missing_intermediate_stop_is_not_an_ar_training_pair(workspace):
    inputs, _, protocol = setup(workspace)
    missing = inputs.training.loc[
        ~(
            inputs.training.trip_id.eq("A0")
            & inputs.training.stop_sequence.astype(int).eq(2)
        )
    ]
    fitted = fit_baselines(missing, inputs.registry.assignments, protocol)
    a0 = fitted["increments"].loc[fitted["increments"].trip_id.eq("A0")]
    assert a0.stop_sequence.astype(int).tolist() == [3]
