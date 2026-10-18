import numpy as np
import pandas as pd
import pytest

from krakbus.calib.sobol import analyze_outputs, design


def options(n=512):
    return {
        "base_samples": n,
        "design_seed": 951,
        "bootstrap_seed": 952,
        "bootstrap_resamples": 64,
        "confidence": 0.95,
    }


def test_sobol_recovers_additive_variance_and_preserves_undefined_constant_output():
    bounds = {"a": {"low": 0.0, "high": 1.0}, "b": {"low": 0.0, "high": 1.0}}
    names, x = design(bounds, options())
    y = np.column_stack([x[:, 0] + 2 * x[:, 1], np.full(len(x), 42.0)])
    result = analyze_outputs(names, x, y, ["sum", "constant"], options())
    estimated = result.loc[result.output.eq("sum")].set_index("parameter")
    assert estimated.loc["a", "S1"] == pytest.approx(0.2, abs=0.03)
    assert estimated.loc["b", "S1"] == pytest.approx(0.8, abs=0.03)
    assert estimated.loc["a", "ST"] == pytest.approx(0.2, abs=0.03)
    assert estimated.loc["b", "ST"] == pytest.approx(0.8, abs=0.03)
    constant = result.loc[result.output.eq("constant")]
    assert constant.S1.isna().all() and constant.ST.isna().all()
    assert set(constant.status) == {"constant_output"}
    with pytest.raises(ValueError, match="niekompletny"):
        analyze_outputs(names, x[:-1], y[:-1], ["sum", "constant"], options())
    corrupted = x.copy()
    corrupted[1, 0] = 0.1234567
    with pytest.raises(ValueError, match="projekt"):
        analyze_outputs(names, corrupted, y, ["sum", "constant"], options())
    y[0, 0] = np.nan
    with pytest.raises(ValueError, match="niekompletny"):
        analyze_outputs(names, x, y, ["sum", "constant"], options())


def test_sobol_requires_power_of_two_and_valid_physical_bounds():
    with pytest.raises(ValueError):
        design({"a": {"low": 0.0, "high": 1.0}}, options(96))
    with pytest.raises(ValueError):
        design({"a": {"low": 0.0, "high": 1.0, "log": True}}, options())


def test_selection_uses_weighted_feature_effects_and_retains_mandatory_globals():
    from krakbus.calib.sobol_report import select_parameters

    features = pd.DataFrame({"weight": [1.0, 10.0]}, index=["a", "b"])
    indices = pd.DataFrame(
        [
            {"parameter": p, "output": "feature/" + f, "mu_star": value}
            for p, f, value in [
                ("x", "a", 5.0),
                ("x", "b", 0.0),
                ("y", "a", 0.0),
                ("y", "b", 1.0),
                ("z", "a", 0.1),
                ("z", "b", 0.0),
            ]
        ]
    )
    selected, _ = select_parameters(
        indices, features, {k: {} for k in ["x", "y", "z"]}, 1, ["z"]
    )
    assert selected == ["y", "z"]
    with pytest.raises(ValueError):
        select_parameters(
            indices, features, {k: {} for k in ["x", "y", "z"]}, 1, ["missing"]
        )


def test_conditional_evaluator_keeps_all_unselected_parameters_fixed():
    from types import SimpleNamespace

    from krakbus.calib.corridor import CorridorSpace
    from krakbus.calib.sobol_report import ConditionalEvaluator
    from krakbus.sim.params import load_sim_config

    parent = CorridorSpace(("169", "179"))
    cfg = load_sim_config()
    base = parent.apply(cfg, parent.values(cfg))
    features = pd.DataFrame(
        {"value": [0.0], "scale": [1.0], "weight": [1.0], "family": ["u"]},
        index=["u/test"],
    )

    def evaluate(model, seeds):
        assert model.model.routes["179"].eta == base.model.routes["179"].eta
        assert model.model.day_effect_sd_s == base.model.day_effect_sd_s
        assert seeds == [101]
        return pd.DataFrame({"value": [model.model.u.sigma_s]}, index=features.index)

    evaluator = ConditionalEvaluator(
        SimpleNamespace(evaluate=evaluate),
        base,
        {"u.sigma_s": {"low": 0.0, "high": 40.0}},
        ["u.sigma_s"],
        features,
        [101],
        ("169", "179"),
    )
    assert evaluator(np.array([0.5])).tolist() == [20.0, 20.0, 20.0]
