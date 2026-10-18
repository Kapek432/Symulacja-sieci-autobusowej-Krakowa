import numpy as np
import pandas as pd
import pytest

from krakbus.calib.validation import score_validation


def tables():
    features = pd.DataFrame(
        {"value": [100.0, 100.0], "scale": [2.0, 4.0], "weight": [0.5, 0.5]},
        index=["a", "b"],
    )
    observed = pd.DataFrame(
        {"value": [10.0, 20.0], "n": [20, 30], "n_days": [3, 3]}, index=["a", "b"]
    )
    baseline = observed.copy()
    baseline["value"] = [12.0, 24.0]
    fitted = observed.copy()
    fitted["value"] = [10.0, 22.0]
    return features, observed, baseline, fitted


def test_validation_uses_valid_observed_values_and_training_weights():
    features, obs, baseline, fitted = tables()
    comparison, result = score_validation(features, obs, baseline, fitted)
    assert result["baseline_distance"] == pytest.approx(1)
    assert result["fitted_distance"] == pytest.approx(0.25)
    assert result["complete"]
    assert comparison.observed.tolist() == [10.0, 20.0]
    assert features.value.tolist() == [
        100.0,
        100.0,
    ]  # training reference never modified


def test_validation_never_hides_missing_active_features():
    features, obs, baseline, fitted = tables()
    fitted.loc["b", "value"] = np.nan
    _comparison, result = score_validation(features, obs, baseline, fitted)
    assert not result["complete"]
    assert result["fitted_distance"] is None
    assert result["missing"]["fitted"] == ["b"]
    obs = obs.drop(index="a")
    _, result = score_validation(features, obs, baseline, fitted)
    assert result["baseline_distance"] is None
    assert result["missing"]["observed"] == ["a"]


def test_validation_checks_engine_and_summary_runtime():
    import optuna

    from krakbus.calib.validation import check_runtime, runtime_identity

    identity = runtime_identity()
    check_runtime(identity)
    broken = {"code": dict(identity["code"]), "versions": dict(identity["versions"])}
    broken["code"]["src/krakbus/calib/summary.py"] = "different"
    with pytest.raises(ValueError, match="runtime"):
        check_runtime(broken)
    broken = {"code": dict(identity["code"]), "versions": dict(identity["versions"])}
    broken["versions"]["optuna"] = "different-" + optuna.__version__
    with pytest.raises(ValueError, match="runtime"):
        check_runtime(broken)
