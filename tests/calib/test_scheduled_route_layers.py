"""Stary rejestr nie może zostać użyty jako ponownie dopasowane warstwy."""

import importlib.util
from pathlib import Path

import pytest
import yaml


def load_tool():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/refit_scheduled_routes.py"
    )
    spec = importlib.util.spec_from_file_location("scheduled_routes_tool", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    "change", ["missing_rule", "false_rule", "old_snapshot", "no_chronology"]
)
def test_refit_rejects_historical_or_mixed_layers(tmp_path, change):
    module = load_tool()
    raw = {
        "model": {"not_before_schedule": True, "min_travel_s": 1.0},
        "calibration": {"training_snapshot_sha256": "new-snapshot"},
    }
    if change == "missing_rule":
        del raw["model"]["not_before_schedule"]
    elif change == "false_rule":
        raw["model"]["not_before_schedule"] = False
    elif change == "old_snapshot":
        raw["calibration"]["training_snapshot_sha256"] = "old-snapshot"
    else:
        raw["model"]["min_travel_s"] = None
    (tmp_path / "global.yaml").write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="warstw"):
        module.verify_refit_layers(tmp_path, {"snapshot_sha256": "new-snapshot"})


def test_refit_accepts_matching_explicit_policy(tmp_path):
    module = load_tool()
    (tmp_path / "global.yaml").write_text(
        yaml.safe_dump(
            {
                "model": {"not_before_schedule": True, "min_travel_s": 1.0},
                "calibration": {
                    "training_snapshot_sha256": "new-snapshot",
                    "source_model_sha256": "new-global",
                },
            }
        )
    )
    (tmp_path / "groups.yaml").write_text(
        yaml.safe_dump(
            {
                "provenance": {
                    "training_snapshot_sha256": "new-snapshot",
                    "source_global_model_sha256": "new-global",
                }
            }
        )
    )
    module.verify_refit_layers(tmp_path, {"snapshot_sha256": "new-snapshot"})


@pytest.mark.parametrize(
    "change", ["old_group_snapshot", "other_global_fit", "missing_group_provenance"]
)
def test_refit_rejects_groups_from_another_fit(tmp_path, change):
    module = load_tool()
    (tmp_path / "global.yaml").write_text(
        yaml.safe_dump(
            {
                "model": {"not_before_schedule": True, "min_travel_s": 1.0},
                "calibration": {
                    "training_snapshot_sha256": "new-snapshot",
                    "source_model_sha256": "new-global",
                },
            }
        )
    )
    provenance = {
        "training_snapshot_sha256": "new-snapshot",
        "source_global_model_sha256": "new-global",
    }
    if change == "old_group_snapshot":
        provenance["training_snapshot_sha256"] = "old-snapshot"
    elif change == "other_global_fit":
        provenance["source_global_model_sha256"] = "other-global"
    else:
        provenance = {}
    (tmp_path / "groups.yaml").write_text(yaml.safe_dump({"provenance": provenance}))
    with pytest.raises(ValueError, match="grup"):
        module.verify_refit_layers(tmp_path, {"snapshot_sha256": "new-snapshot"})


def test_retry_flag_dispatches_explicit_retry_instead_of_skipping_reports(
    tmp_path, monkeypatch
):
    import sys

    module = load_tool()
    calls = []
    monkeypatch.setattr(
        module,
        "retry_run",
        lambda root, registry, jobs: calls.append((root, registry, jobs)),
        raising=False,
    )
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "refit_scheduled_routes.py",
            "--root",
            str(tmp_path),
            "--registry",
            str(tmp_path / "registry"),
            "--retry-failed",
        ],
    )
    module.main()
    assert calls == [(tmp_path, tmp_path / "registry", 3)]


def test_runner_exception_records_failure_instead_of_leaving_running_status(
    tmp_path, monkeypatch
):
    import json
    import sys

    module = load_tool()
    (tmp_path / "progress.json").write_text(
        json.dumps({"stage": "routes", "status": "running", "published_batch": 3})
    )

    def fail(*args):
        raise RuntimeError("publication failed")

    monkeypatch.setattr(module, "run", fail)
    monkeypatch.setattr(
        sys, "argv", ["refit_scheduled_routes.py", "--root", str(tmp_path)]
    )
    with pytest.raises(RuntimeError, match="publication failed"):
        module.main()
    state = json.loads((tmp_path / "progress.json").read_text())
    assert state["status"] == "failed"
    assert state["published_batch"] == 3
    assert state["error"] == "publication failed"


def test_crashed_original_batch_requires_resume_before_warm_retry(tmp_path):
    import json

    module = load_tool()
    (tmp_path / "routes").mkdir()
    (tmp_path / "routes/result.json").write_text(
        json.dumps({"status_counts": {"crashed": 1}})
    )
    with pytest.raises(ValueError, match="parti"):
        module.retry_run(tmp_path, tmp_path / "registry", 3)
