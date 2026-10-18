from dataclasses import asdict
from pathlib import Path

import pytest
import yaml

from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.sim.params import load_sim_config, local_params


def registry(tmp_path):
    raw = yaml.safe_load(Path("configs/sim.yaml").read_text())
    raw["calibration"] = {
        "training_routes": ["A"],
        "excluded_routes": ["X"],
        "status": "frozen_for_validation",
    }
    (tmp_path / "global.yaml").write_text(yaml.safe_dump(raw))
    local = {k: raw["model"][k] for k in ["drift_s_per_min", "eta", "loop"]}
    groups = {
        "schema_version": 1,
        "grouping": {
            "training_routes": ["A"],
            "excluded_routes": ["X"],
            "assignments": {"A": "frequent", "X": "regular"},
        },
        "groups": {
            "pooled": local,
            "regular": {**local, "loop": {**local["loop"], "l_min_s": 123}},
        },
    }
    (tmp_path / "groups.yaml").write_text(yaml.safe_dump(groups))
    (tmp_path / "routes").mkdir()
    route = {**local, "loop": {**local["loop"], "l_min_s": 299}}
    (tmp_path / "routes/X.yaml").write_text(
        yaml.safe_dump({"route_id": "X", "params": route})
    )
    return ModelRegistry.load(tmp_path)


def test_registry_loo_ignores_route_override_and_unknown_uses_pooled(tmp_path):
    reg = registry(tmp_path)
    config, source = reg.resolve(["X", "unknown"], leave_line_out=True)
    assert local_params(config.model, "X").loop.l_min_s == 123
    assert source == {"X": "group:regular", "unknown": "group:pooled"}
    normal, sources = reg.resolve(["X"])
    assert local_params(normal.model, "X").loop.l_min_s == 299
    assert sources["X"] == "route"
    assert asdict(config.model.u) == asdict(
        load_sim_config(tmp_path / "global.yaml").model.u
    )


def test_registry_rejects_heldout_training_and_infinite_local(tmp_path):
    registry(tmp_path)
    raw = yaml.safe_load((tmp_path / "groups.yaml").read_text())
    raw["grouping"]["training_routes"] = ["A", "X"]
    (tmp_path / "groups.yaml").write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="walidacyj"):
        ModelRegistry.load(tmp_path)
    raw["grouping"]["training_routes"] = ["A"]
    raw["groups"]["pooled"]["eta"]["scale_s"] = float("inf")
    (tmp_path / "groups.yaml").write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError):
        ModelRegistry.load(tmp_path)


def test_holdout_batch_requires_actual_matching_frozen_predictions(tmp_path):
    reg = registry(tmp_path)
    require_loo_freeze(reg, ["A"])
    with pytest.raises(ValueError, match="leave-line-out"):
        require_loo_freeze(reg, ["X"])


def test_freeze_flag_does_not_accept_merely_well_formed_commit_hash(tmp_path):
    from krakbus.calib.freeze import verify_model_commit
    reg = registry(tmp_path)
    with pytest.raises(ValueError, match='commit'):
        verify_model_commit(reg,'0'*40)
