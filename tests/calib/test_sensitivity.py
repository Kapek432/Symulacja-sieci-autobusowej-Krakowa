import numpy as np
import pandas as pd
import pytest

from krakbus.calib.sensitivity_design import (
    analyze_outputs,
    design,
    outputs,
    physical_values,
)

OPTIONS = {
    "trajectories": 8,
    "levels": 4,
    "design_seed": 731,
    "bootstrap_seed": 732,
    "bootstrap_resamples": 1000,
    "confidence": 0.95,
}


def test_design_is_repeatable_and_log_mapping_uses_unit_coordinates():
    bounds = {
        "linear": {"low": -2.0, "high": 2.0},
        "log": {"low": 1.0, "high": 100.0, "log": True},
    }
    names, x = design(bounds, OPTIONS)
    assert names == ["linear", "log"]
    assert x.shape == (24, 2)
    np.testing.assert_array_equal(x, design(bounds, OPTIONS)[1])
    for trajectory in x.reshape(8, 3, 2):
        changes = np.abs(np.diff(trajectory, axis=0)) > 1e-8
        assert changes.sum(axis=1).tolist() == [1, 1]
        assert changes.sum(axis=0).tolist() == [1, 1]
    assert physical_values(names, np.array([0.5, 0.5]), bounds) == pytest.approx(
        {"linear": 0.0, "log": 10.0}
    )
    with pytest.raises(ValueError):
        design(bounds, {**OPTIONS, "levels": 3})
    with pytest.raises(ValueError):
        physical_values(names, np.array([np.nan, 0.5]), bounds)


def test_morris_recovers_linear_effects_and_zero_effect():
    bounds = {n: {"low": 0.0, "high": 1.0} for n in ["a", "b", "c"]}
    names, x = design(bounds, OPTIONS)
    y = (2 * x[:, 0] - 3 * x[:, 1])[:, None]
    result = analyze_outputs(names, x, y, ["d"], OPTIONS).set_index("parameter")
    np.testing.assert_allclose(result.loc[names, "mu"], [2, -3, 0], atol=1e-12)
    np.testing.assert_allclose(result.loc[names, "mu_star"], [2, 3, 0], atol=1e-12)
    assert result.sigma.max() < 1e-12
    assert result.mu_star_conf.max() < 1e-12
    y[0, 0] = np.nan
    with pytest.raises(ValueError, match="niekompletn"):
        analyze_outputs(names, x, y, ["d"], OPTIONS)


def test_outputs_preserve_feature_influence_despite_scalar_compensation():
    f = pd.DataFrame(
        {
            "value": [0.0, 0.0],
            "scale": [2.0, 2.0],
            "weight": [0.5, 0.5],
            "family": ["u", "u"],
        },
        index=["u/a", "u/b"],
    )
    first = pd.DataFrame({"value": [2.0, 4.0]}, index=f.index)
    second = pd.DataFrame({"value": [4.0, 2.0]}, index=f.index)
    names, a = outputs(first, f)
    _, b = outputs(second, f)
    assert a[0] == b[0] == 1.5
    assert names == ["distance", "family/u", "feature/u/a", "feature/u/b"]
    assert not np.array_equal(a[2:], b[2:])
    with pytest.raises(ValueError, match="aktywnej"):
        outputs(first.iloc[:1], f)


def test_checkpoint_survives_interruption_and_rejects_tampering(tmp_path):
    from krakbus.calib.sensitivity import evaluate_project

    x = np.array([[0.0], [0.5], [1.0]])
    called = []

    def interrupted(point):
        called.append(float(point[0]))
        if point[0] == 0.5:
            raise RuntimeError("interrupted")
        return np.array([point[0]])

    with pytest.raises(RuntimeError):
        evaluate_project(x, ["distance"], interrupted, tmp_path)
    assert called == [0.0, 0.5]
    called.clear()

    def resumed(point):
        called.append(float(point[0]))
        return np.array([point[0]])

    values, errors = evaluate_project(x, ["distance"], resumed, tmp_path)
    assert called == [0.5, 1.0]
    assert errors == []
    np.testing.assert_array_equal(values[:, 0], x[:, 0])
    checkpoint = tmp_path / "points/000000.json"
    checkpoint.write_text(checkpoint.read_text().replace("0.0", "9.0"))
    with pytest.raises(ValueError, match="checkpoint"):
        evaluate_project(x, ["distance"], resumed, tmp_path)


def test_invalid_point_is_preserved_without_silently_dropping_trajectory(tmp_path):
    from krakbus.calib.sensitivity import evaluate_project

    def invalid(point):
        if point[0] == 0:
            raise ValueError("brak aktywnej cechy")
        return np.array([1.0])

    y, errors = evaluate_project(
        np.array([[0.0], [1.0]]), ["distance"], invalid, tmp_path
    )
    assert np.isnan(y[0, 0]) and y[1, 0] == 1.0
    assert errors == [{"point": 0, "reason": "brak aktywnej cechy"}]


def test_screen_resumes_frozen_project_and_materializes_report(tmp_path, monkeypatch):
    from dataclasses import asdict
    from types import SimpleNamespace

    import optuna

    from krakbus.calib.context import CalibrationContext
    from krakbus.calib.corridor import CorridorSpace
    from krakbus.calib.fit import fit_study
    from krakbus.calib.objective import FrozenObjective
    from krakbus.calib.sensitivity import screen
    from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
    from krakbus.config import ROOT
    from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config

    space = CorridorSpace(("169", "179"))
    base = space.apply(load_sim_config(), space.values(load_sim_config()))
    features = pd.DataFrame(
        {"value": [0.0], "scale": [1.0], "weight": [1.0], "family": ["u"]},
        index=["u/pair"],
    )

    def model_output(model, seeds):
        return pd.DataFrame({"value": [model.model.u.sigma_s]}, index=features.index)

    context = SimpleNamespace(
        sim_config=base, networks={"2026-10-05": None}, evaluate=model_output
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
    settings = {
        "sampler_seed": 517,
        "startup_trials": 2,
        "seeds": [101, 202],
        "bounds": {
            k: {"low": v - 0.1, "high": v + 0.1} for k, v in space.values(base).items()
        },
    }
    fit = tmp_path / "fit"
    fit_study(
        context,
        FrozenObjective(features),
        settings,
        contract,
        fit,
        2,
        resume=False,
        space=space,
    )
    monkeypatch.setattr(CalibrationContext, "load", lambda *a, **k: context)
    options = {**OPTIONS, "trajectories": 2}
    directory = tmp_path / "screen"
    counter = [0]

    def interrupted(model, seeds):
        counter[0] += 1
        if counter[0] == 3:
            raise RuntimeError("interrupted")
        return model_output(model, seeds)

    context.evaluate = interrupted
    with pytest.raises(RuntimeError):
        screen(snapshot, fit, directory, options)
    with pytest.raises(ValueError, match="zmienione"):
        screen(snapshot, fit, directory, {**options, "design_seed": 100}, resume=True)
    context.evaluate = model_output
    report = screen(snapshot, fit, directory, options, resume=True)
    meta = verify_snapshot(report)["metadata"]["report"]
    assert meta["status"] == "screening_complete"
    assert meta["invalid_points"] == []
    assert not meta["freeze_performed"]
    indices = pd.read_parquet(report / "indices.parquet")
    assert indices.loc[
        (indices.parameter == "u.sigma_s") & (indices.output == "distance"), "mu_star"
    ].iloc[0] == pytest.approx(0.2)
    assert (report / "morris-ranking.png").exists()
    with pytest.raises(ValueError, match="niezmienny"):
        screen(snapshot, fit, directory, options, resume=True)

    local_options = {**options, "scope": "local", "local_radius_fraction": 0.1}
    counter[0] = 0
    context.evaluate = interrupted
    with pytest.raises(RuntimeError):
        screen(snapshot, fit, tmp_path / "local", local_options)
    context.evaluate = model_output
    with pytest.raises(ValueError, match="zmienione"):
        screen(
            snapshot,
            fit,
            tmp_path / "local",
            {**local_options, "local_radius_fraction": 0.05},
            resume=True,
        )
    local_report = screen(snapshot, fit, tmp_path / "local", local_options, resume=True)
    local_meta = verify_snapshot(local_report)["metadata"]
    assert local_meta["report"]["scope"] == "local"
    assert local_meta["center"]["u.sigma_s"] == pytest.approx(
        local_meta["anchor_distance"]
    )
    assert (
        local_meta["bounds"]["u.sigma_s"]["high"]
        - local_meta["bounds"]["u.sigma_s"]["low"]
        < 0.2
    )
    assert local_meta["global_bounds"] == settings["bounds"]
    calls = []
    interrupt_once = [True]

    def seeded_output(model, seeds):
        calls.append(list(seeds))
        if interrupt_once[0] and len(calls) == 4:
            interrupt_once[0] = False
            raise RuntimeError("interrupted independent seeds")
        return model_output(model, seeds).assign(
            value=lambda frame: (
                frame.value + (sum(seeds) - sum(settings["seeds"])) * 0.001
            )
        )

    context.evaluate = seeded_output
    independent_options = {**local_options, "evaluation_seeds": [404, 505, 606]}
    with pytest.raises(RuntimeError):
        screen(snapshot, fit, tmp_path / "independent", independent_options)
    with pytest.raises(ValueError, match="zmienione"):
        screen(
            snapshot,
            fit,
            tmp_path / "independent",
            {**independent_options, "evaluation_seeds": [707, 808, 909]},
            resume=True,
        )
    calls.clear()
    independent_path = screen(
        snapshot, fit, tmp_path / "independent", independent_options, resume=True
    )
    independent = verify_snapshot(independent_path)["metadata"]
    assert independent["seeds"] == [404, 505, 606]
    assert independent["training_seeds"] == settings["seeds"]
    assert independent["training_anchor_distance"] == pytest.approx(
        local_meta["anchor_distance"]
    )
    assert independent["anchor_distance"] == pytest.approx(
        local_meta["anchor_distance"] + 0.001 * (1515 - 303)
    )
    assert calls[0] == settings["seeds"]
    assert all(seeds == [404, 505, 606] for seeds in calls[1:])
    context.evaluate = lambda model, seeds: model_output(model, seeds).assign(
        value=lambda frame: frame.value + 1.0
    )
    with pytest.raises(ValueError, match="środka"):
        screen(snapshot, fit, tmp_path / "bad-anchor", local_options)
    context.evaluate = model_output

    context.evaluate = lambda model, seeds: pd.DataFrame(
        {"value": [np.nan]}, index=features.index
    )
    failed = screen(snapshot, fit, tmp_path / "incomplete", options)
    failed_report = verify_snapshot(failed)["metadata"]["report"]
    assert failed_report["status"] == "incomplete_features"
    assert len(failed_report["invalid_points"]) == failed_report["points"]
    assert pd.read_parquet(failed / "indices.parquet").empty
    assert not (failed / "morris-ranking.png").exists()


def test_parallel_points_match_serial_and_resume(tmp_path):
    import multiprocessing
    from concurrent.futures import ProcessPoolExecutor

    from krakbus.calib.sensitivity import evaluate_project

    x = np.array([[0.0], [0.5], [1.0]])
    serial, _ = evaluate_project(x, ["distance"], np.square, tmp_path / "serial")
    with ProcessPoolExecutor(
        max_workers=2, mp_context=multiprocessing.get_context("spawn")
    ) as pool:
        parallel, errors = evaluate_project(
            x, ["distance"], np.square, tmp_path / "parallel", executor=pool
        )
    np.testing.assert_array_equal(parallel, serial)
    assert errors == []


def test_local_bounds_use_original_normalized_scale_and_clip_edges():
    from copy import deepcopy

    from krakbus.calib.sensitivity_design import local_bounds

    bounds = {
        "linear": {"low": -12.0, "high": 12.0},
        "log": {"low": 1.0, "high": 100.0, "log": True},
    }
    original = deepcopy(bounds)
    result = local_bounds(bounds, {"linear": 0.0, "log": 10.0}, 0.1)
    assert result["linear"] == pytest.approx({"low": -2.4, "high": 2.4})
    assert result["log"]["low"] == pytest.approx(10**0.8)
    assert result["log"]["high"] == pytest.approx(10**1.2)
    assert result["log"]["log"]
    clipped = local_bounds(bounds, {"linear": -12.0, "log": 100.0}, 0.1)
    assert clipped["linear"]["low"] == -12.0
    assert clipped["linear"]["high"] == pytest.approx(-9.6)
    assert clipped["log"]["high"] == 100.0
    assert bounds == original
    for center in [
        {"linear": 13.0, "log": 10.0},
        {"linear": np.nan, "log": 10.0},
        {"linear": 0.0},
    ]:
        with pytest.raises(ValueError):
            local_bounds(bounds, center, 0.1)
    for radius in [0, -0.1, 0.5, np.nan]:
        with pytest.raises(ValueError):
            local_bounds(bounds, {"linear": 0.0, "log": 10.0}, radius)


def test_evaluation_seeds_are_explicit_unique_and_disjoint():
    from krakbus.calib.sensitivity import evaluation_seeds

    assert evaluation_seeds([101, 202, 303], None) == [101, 202, 303]
    assert evaluation_seeds([101, 202, 303], [404, 505, 606]) == [404, 505, 606]
    for seeds in [[], [404, 404], [101, 404], [-1], [1.5], [True], ["404"]]:
        with pytest.raises(ValueError):
            evaluation_seeds([101, 202, 303], seeds)
