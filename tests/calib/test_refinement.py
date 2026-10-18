from dataclasses import asdict
from types import SimpleNamespace

import numpy as np
import optuna
import pandas as pd
import pytest

from krakbus.calib.context import CalibrationContext
from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import fit_study
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.refinement import refine
from krakbus.calib.sensitivity import screen
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability import read_run
from krakbus.config import ROOT
from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config


def test_refinement_reuses_frozen_objective_and_verified_neighborhood(
    tmp_path, monkeypatch
):
    space = CorridorSpace(("169", "179"))
    cfg = load_sim_config()
    base = space.apply(cfg, space.values(cfg))
    features = pd.DataFrame(
        {"value": [0.0], "scale": [1.0], "weight": [1.0], "family": ["u"]},
        index=["u/pair"],
    )
    context = SimpleNamespace(
        sim_config=base,
        networks={"2026-10-05": None},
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
        4,
        resume=False,
        space=space,
    )
    monkeypatch.setattr(CalibrationContext, "load", lambda *a, **k: context)
    options = {
        "scope": "local",
        "local_radius_fraction": 0.1,
        "trajectories": 2,
        "levels": 4,
        "design_seed": 731,
        "bootstrap_seed": 732,
        "bootstrap_resamples": 10,
        "confidence": 0.95,
    }
    neighborhood = screen(snapshot, fit, tmp_path / "screen", options)
    old = read_run(fit, tmp_path)
    out = tmp_path / "refined"
    refine(snapshot, fit, neighborhood, out, sampler_seed=617, trials=3)
    refined = read_run(out, tmp_path)
    meta = verify_snapshot(out / "prepared")["metadata"]
    assert asdict(refined["baseline"]) == asdict(old["model"])
    assert (
        meta["settings"]["bounds"]
        == verify_snapshot(neighborhood)["metadata"]["bounds"]
    )
    assert meta["settings"]["sampler_seed"] == 617
    pd.testing.assert_frame_equal(refined["features"], old["features"])
    assert refined["result"]["baseline_value"] == old["result"]["best_value"]
    assert (out / "layers/global.yaml").exists()
    refine(snapshot, fit, neighborhood, out, sampler_seed=617, trials=4, resume=True)
    assert read_run(out, tmp_path)["result"]["n_trials"] == 4
    with pytest.raises(ValueError, match="kontrakt"):
        refine(
            snapshot, fit, neighborhood, out, sampler_seed=618, trials=5, resume=True
        )
    bad_meta = verify_snapshot(neighborhood)["metadata"]
    bad_meta["fit_best_sha256"] = "wrong"
    bad = create_snapshot(tmp_path, "bad", bad_meta, {}, {})
    with pytest.raises(ValueError, match="źródł|fit"):
        refine(
            snapshot, fit, bad, tmp_path / "bad-refinement", sampler_seed=617, trials=3
        )

    incomplete_meta = verify_snapshot(neighborhood)["metadata"]
    incomplete_meta["report"]["status"] = "incomplete_features"
    incomplete = create_snapshot(tmp_path, "incomplete", incomplete_meta, {}, {})
    with pytest.raises(ValueError, match="kompletny"):
        refine(
            snapshot,
            fit,
            incomplete,
            tmp_path / "incomplete-fit",
            sampler_seed=617,
            trials=3,
        )
    changed_meta = verify_snapshot(neighborhood)["metadata"]
    changed_meta["bounds"]["u.sigma_s"]["low"] += 0.001
    changed = create_snapshot(
        tmp_path,
        "changed-bounds",
        changed_meta,
        {"inputs/objective.parquet": features.rename_axis("feature").reset_index()},
        {},
    )
    with pytest.raises(ValueError, match="granice"):
        refine(
            snapshot, fit, changed, tmp_path / "changed-fit", sampler_seed=617, trials=3
        )
