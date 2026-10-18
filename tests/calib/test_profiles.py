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
from krakbus.calib.profiles import FixedSpace, profile
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config


def test_fixed_space_preserves_fixed_parameter_and_rejects_missing_nuisance():
    cfg = load_sim_config()
    parent = CorridorSpace(("169", "179"))
    base = parent.apply(cfg, parent.values(cfg))
    space = FixedSpace(parent, "u.sigma_s", 12.0)
    values = space.values(base)
    assert "u.sigma_s" not in values
    model = space.apply(base, values)
    assert model.model.u.sigma_s == 12.0
    assert space.values(model) == values
    with pytest.raises(ValueError):
        space.apply(base, {**values, "u.sigma_s": 8.0})


def test_profile_reoptimizes_nuisance_checkpoints_and_does_not_publish_winner(
    tmp_path, monkeypatch
):
    cfg = load_sim_config()
    parent = CorridorSpace(("169", "179"))
    base = parent.apply(cfg, parent.values(cfg))
    features = pd.DataFrame(
        {"value": [0.0], "scale": [1.0], "weight": [1.0], "family": ["u"]},
        index=["u/pair"],
    )

    def evaluate(model, seeds):
        value = (model.model.u.sigma_s - 8.0) ** 2 + (
            model.model.routes["169"].eta.scale_s - 15.0
        ) ** 2
        return pd.DataFrame({"value": [value]}, index=features.index)

    context = SimpleNamespace(
        sim_config=base, networks={"day": None}, evaluate=evaluate
    )
    snapshot = create_snapshot(
        tmp_path, "data", {}, {}, {"sim.yaml": DEFAULT_SIM_CONFIG}
    )
    contract = {
        "stage": parent.stage,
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
            k: {"low": v - 0.1, "high": v + 0.1} for k, v in parent.values(base).items()
        },
    }
    source = tmp_path / "source"
    fit_study(
        context,
        FrozenObjective(features),
        settings,
        contract,
        source,
        3,
        resume=False,
        space=parent,
    )
    monkeypatch.setattr(CalibrationContext, "load", lambda *a, **k: context)
    options = {
        "restart_seeds": [817],
        "trials": 3,
        "late_window": 1,
        "workers": 1,
        "boundary_fraction": 0.05,
        "late_improvement_tol": 0.02,
    }
    out = tmp_path / "profile"
    calls = [0]

    def interrupted(model, seeds):
        calls[0] += 1
        if calls[0] == 2:
            raise RuntimeError("interrupt")
        return evaluate(model, seeds)

    context.evaluate = interrupted
    with pytest.raises(RuntimeError):
        profile(snapshot, source, out, "u.sigma_s", options)
    context.evaluate = evaluate
    report = profile(snapshot, source, out, "u.sigma_s", options, resume=True)
    meta = verify_snapshot(report)["metadata"]["report"]
    assert meta["status"] == "pilot_complete"
    assert not meta["freeze_performed"]
    grid = pd.read_parquet(report / "profile.parquet").set_index("fixed_value")
    assert grid.loc[8.0, "profile_value"] == pytest.approx(0.0)
    assert grid.loc[7.9, "profile_value"] == pytest.approx(0.01)
    assert grid.loc[8.1, "profile_value"] == pytest.approx(0.01)
    assert not (out / "best.yaml").exists()
    for p in (out / "jobs").iterdir():
        if not p.is_dir():
            continue
        record = verify_snapshot(p / "prepared")["metadata"]
        assert "u.sigma_s" not in record["settings"]["bounds"]
        assert record["contract"]["profile"]["fixed_value"] in [7.9, 8.0, 8.1]
    assert (report / "profile.png").exists()
