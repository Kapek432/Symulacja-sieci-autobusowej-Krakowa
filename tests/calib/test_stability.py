import numpy as np
import pandas as pd
import pytest

from krakbus.calib.stability import (
    budget_diagnostics,
    compatible_runs,
    incumbent_curve,
    parameter_diagnostics,
)


def test_runtime_diagnostic_controller_change_does_not_invalidate_legacy_solver():
    import optuna

    from krakbus.calib.snapshot import sha256
    from krakbus.calib.stability import check_runtime
    from krakbus.config import ROOT

    contract = {
        "code": {
            str(p.relative_to(ROOT)): sha256(p) for p in (ROOT / "src").rglob("*.py")
        },
        "versions": {
            "optuna": optuna.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }
    contract["code"]["src/krakbus/calib/validation.py"] = "archived-controller"
    check_runtime(contract)
    contract["code"]["src/krakbus/sim/noise.py"] = "changed-solver"
    with pytest.raises(ValueError, match="runtime"):
        check_runtime(contract)


def test_curve_keeps_failed_attempts_and_checks_full_budget():
    trials = pd.DataFrame(
        {
            "number": [0, 1, 2, 3],
            "state": ["COMPLETE", "FAIL", "COMPLETE", "COMPLETE"],
            "value": [10.0, None, 7.0, 8.0],
        }
    )
    curve = incumbent_curve(trials)
    assert curve.best.tolist() == [10.0, 10.0, 7.0, 7.0]
    report = budget_diagnostics(curve, [2, 4], 2)
    assert report["budgets"] == {"2": 10.0, "4": 7.0}
    assert report["late_relative_improvement"] == pytest.approx(0.3)
    with pytest.raises(ValueError, match="budżet"):
        budget_diagnostics(curve, [2, 5], 2)


def test_parameter_span_respects_log_bounds_and_reports_boundary():
    bounds = {
        "eta": {"low": 1.0, "high": 100.0, "log": True},
        "u.sigma_s": {"low": 0.0, "high": 40.0},
    }
    values = [{"eta": 1.0, "u.sigma_s": 10.0}, {"eta": 10.0, "u.sigma_s": 30.0}]
    result = parameter_diagnostics(values, bounds, 0.05).set_index("parameter")
    assert result.loc["eta", "span_fraction"] == pytest.approx(0.5)
    assert result.loc["u.sigma_s", "span_fraction"] == pytest.approx(0.5)
    assert result.loc["eta", "near_boundary"]


def record(seed=517):
    return {
        "contract": {
            "snapshot_sha256": "same",
            "routes": ["A", "B"],
            "code": {"x": "sha"},
        },
        "settings": {
            "sampler_seed": seed,
            "seeds": [1, 2],
            "bounds": {"x": {"low": 0.0, "high": 1.0}},
        },
    }


def test_compatibility_allows_only_sampler_seed_difference():
    compatible_runs([record(517), record(518), record(519)])
    with pytest.raises(ValueError, match="różne"):
        compatible_runs([record(517), record(517)])
    changed = record(518)
    changed["settings"]["seeds"] = [3, 4]
    with pytest.raises(ValueError, match="kontrakt"):
        compatible_runs([record(), changed])
    changed = record(518)
    changed["contract"]["snapshot_sha256"] = "different"
    with pytest.raises(ValueError, match="kontrakt"):
        compatible_runs([record(), changed])


def test_assessment_materializes_immutable_report(tmp_path, monkeypatch):
    from dataclasses import asdict
    from types import SimpleNamespace

    import optuna

    from krakbus.calib.context import CalibrationContext
    from krakbus.calib.corridor import CorridorSpace
    from krakbus.calib.fit import fit_study
    from krakbus.calib.objective import FrozenObjective
    from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
    from krakbus.calib.stability import assess_runs
    from krakbus.config import ROOT
    from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config

    cfg = load_sim_config()
    space = CorridorSpace(("169", "179"))
    base = space.apply(cfg, space.values(cfg))
    features = pd.DataFrame(
        {"value": [0.0], "scale": [1.0], "weight": [1.0]},
        index=["u/169/179/correlation"],
    )
    context = SimpleNamespace(
        sim_config=base,
        networks={"2026-10-05": None, "2026-10-06": None},
        evaluate=lambda model, seeds: pd.DataFrame(
            {"value": [model.model.u.sigma_s]}, index=features.index
        ),
    )
    snapshot = create_snapshot(
        tmp_path, "data", {}, {}, {"sim.yaml": DEFAULT_SIM_CONFIG}
    )
    contract = {
        "stage": space.stage,
        "routes": ["169", "179"],
        "sim_config": asdict(base),
        "snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "code": {
            str(p.relative_to(ROOT)): sha256(p) for p in (ROOT / "src").rglob("*.py")
        },
        "versions": {
            "optuna": optuna.__version__,
            "numpy": np.__version__,
            "pandas": pd.__version__,
        },
    }
    runs = []
    for seed in [517, 518]:
        settings = {
            "sampler_seed": seed,
            "startup_trials": 2,
            "seeds": [1, 2],
            "bounds": {
                k: {"low": v - 0.1, "high": v + 0.1}
                for k, v in space.values(base).items()
            },
        }
        path = tmp_path / f"run-{seed}"
        fit_study(
            context,
            FrozenObjective(features),
            settings,
            contract,
            path,
            3,
            resume=False,
            space=space,
        )
        runs.append(path)
    monkeypatch.setattr(CalibrationContext, "load", lambda *a, **k: context)
    options = {
        "sampler_seeds": [517, 518],
        "trial_budgets": [2, 3],
        "evaluation_seeds": [4, 5],
        "late_window": 1,
        "late_improvement_tol": 0.02,
        "score_spread_tol": 0.1,
        "global_parameter_span_tol": 0.2,
        "boundary_fraction": 0.05,
    }
    output = tmp_path / "report"
    assess_runs(snapshot, runs, output, options)
    report = verify_snapshot(output)["metadata"]["report"]
    assert report["partition"] == "calib"
    assert not report["freeze_performed"]
    assert len(report["additional_seed_results"]) == 2
    assert (output / "budget-curve.png").exists()
    assert (output / "budget-curve.pdf").exists()
    with pytest.raises(ValueError, match="niezmienny"):
        assess_runs(snapshot, runs, output, options)


def test_extra_seeds_can_reject_models_even_when_mutual_ranking_is_unchanged():
    from krakbus.calib.stability_metrics import additional_seed_diagnostics

    results = [
        {
            "sampler_seed": seed,
            "training_distance": distance,
            "additional_seed_distance": distance,
            "invalid": None,
        }
        for seed, distance in [(517, 7.0), (518, 8.0), (519, 9.0)]
    ]
    report = additional_seed_diagnostics(results, 5.0)
    assert report["rank_inversions"] == []
    assert report["training_selected_sampler"] == 517
    assert report["selected_baseline_regression"]
    # New seeds do not select a different model, even if ranking reverses.
    results[0]["additional_seed_distance"] = 10.0
    report = additional_seed_diagnostics(results, 5.0)
    assert report["rank_inversions"]
    assert report["training_selected_sampler"] == 517
