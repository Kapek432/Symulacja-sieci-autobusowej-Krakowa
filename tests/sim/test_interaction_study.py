from dataclasses import asdict

import numpy as np
import optuna
import pandas as pd
import pytest
import yaml

from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import fit_study
from krakbus.calib.interaction_study import calibrate, load_variant, write_variant
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.sim.interactions import InteractionPolicy

from .test_calibration_api import context


def test_variant_round_trip_preserves_stop_policy_and_model(small_net, tmp_path):
    base, _, _ = context(small_net)
    policy = InteractionPolicy("stop", 20.0, 0.25)
    path = tmp_path / "variant.yaml"
    write_variant(path, base.sim_config, policy)
    model, restored = load_variant(path)
    assert asdict(model) == asdict(base.sim_config)
    assert restored == policy


def test_conditional_study_retains_sources_policies_and_positive_candidates(
    small_net, tmp_path, monkeypatch
):
    from krakbus.calib.context import CalibrationContext

    base, _, objective = context(small_net)
    parent = CorridorSpace(("A", "B"))
    base.sim_config = parent.apply(base.sim_config, parent.values(base.sim_config))
    snapshot = create_snapshot(tmp_path, "data", {}, {}, {})
    settings = {
        "seeds": [1, 2],
        "sampler_seed": 1,
        "startup_trials": 2,
        "bounds": {
            k: {"low": value - 0.1, "high": value + 0.1}
            for k, value in parent.values(base.sim_config).items()
        },
    }
    contract = {
        "stage": parent.stage,
        "schema_version": 1,
        "routes": ["A", "B"],
        "sim_config": asdict(base.sim_config),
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
    source = tmp_path / "source"
    fit_study(
        base, objective, settings, contract, source, 1, resume=False, space=parent
    )
    original = (source / "best.yaml").read_bytes()
    options = {
        "sampler_seeds": [11, 12],
        "default_trials": 3,
        "startup_trials": 2,
        "gamma_bounds": {"low": 0.0, "high": 0.1},
        "clearance_window_s": 20.0,
        "blocking_gains": [0.0, 0.5],
        "evaluation_seeds": [404, 505],
        "workers": 1,
        "material_improvement_fraction": 0.02,
    }
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({"calibration": {"interaction_fit": options}}))
    monkeypatch.setattr(CalibrationContext, "load", lambda *a, **k: base)
    result = calibrate(snapshot, source, tmp_path / "study", config)
    meta = verify_snapshot(result)["metadata"]
    assert meta["nuisance_fixed"] is True and meta["freeze_performed"] is False
    table = pd.read_parquet(result / "comparison.parquet")
    assert {"baseline", "positive-route", "positive-stop", "blocking-0.5"} <= set(
        table.variant
    )
    assert table.loc[table.variant.str.startswith("positive-"), "gamma"].gt(0).all()
    assert (source / "best.yaml").read_bytes() == original
    assert (result / "interactions.png").is_file()
    with pytest.raises(ValueError, match="niezmienny"):
        calibrate(snapshot, source, tmp_path / "study", config)
