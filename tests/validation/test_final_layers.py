"""Warstwy końcowe wymagają pełnych grup i zgodnego modelu wspólnego."""

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot


def test_launcher_resolves_worker_symlink(tmp_path, monkeypatch):
    path = (
        Path(__file__).resolve().parents[2] / "tools/calibration/freeze_final_layers.py"
    )
    spec = importlib.util.spec_from_file_location("final_layers_launcher", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    worker = create_snapshot(tmp_path, "canonical-worker", {}, {}, {})
    root = tmp_path / "run"
    root.mkdir()
    (root / "worker").symlink_to(worker, target_is_directory=True)
    monkeypatch.setattr(module.sys, "argv", [str(path), "--root", str(root)])
    called = []

    def launch(command, **kwargs):
        assert kwargs["cwd"] == worker
        assert kwargs["env"]["PYTHONPATH"] == str(worker / "src")
        called.append(command)

    monkeypatch.setattr(module.subprocess, "run", launch)
    module.main()
    assert len(called) == 1


def test_freeze_checks_both_group_budgets_and_selected_model(tmp_path, monkeypatch):
    path = (
        Path(__file__).resolve().parents[2] / "tools/calibration/freeze_final_layers.py"
    )
    spec = importlib.util.spec_from_file_location("final_layers", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = tmp_path / "run"
    for name in ["training", "worker"]:
        create_snapshot(root, name, {}, {}, {})
    fit = root / "corridor/seed-40102"
    fit.mkdir(parents=True)
    model = fit / "best.yaml"
    model.write_text("model: {}\n")
    setting = tmp_path / "calibration.yaml"
    setting.write_text("calibration: {}\n")
    inputs = create_snapshot(
        root,
        "layers-inputs",
        {},
        {},
        {
            "calibration.yaml": setting,
            "model.yaml": model,
            "training.json": root / "training/snapshot.json",
            "worker.json": root / "worker/snapshot.json",
        },
    )
    config = inputs / "calibration.yaml"
    create_snapshot(
        root / "corridor",
        "selection",
        {"selected_seed": 40102, "model_sha256": sha256(model)},
        {},
        {"seed-40102/best.yaml": model},
    )
    files = {"source/config.yaml": config}
    for seed in [40201, 40202]:
        file = tmp_path / f"trials-{seed}.parquet"
        pd.DataFrame({"state": ["COMPLETE"] * 96}).to_parquet(file)
        files[f"seed-{seed}/trials.parquet"] = file
    report = create_snapshot(
        root / "groups",
        "report",
        {},
        {
            "results.parquet": pd.DataFrame(
                {"sampler_seed": [40201, 40202], "n_trials": [96, 95]}
            )
        },
        files,
    )
    called = []

    def freeze(fit_arg, groups, output, training, config_arg):
        assert fit_arg == fit
        assert groups == report
        assert training == root / "training"
        assert config_arg == config
        output.mkdir(parents=True)
        (output / "global.yaml").write_text("model: global\n")
        (output / "groups.yaml").write_text("groups: {}\n")
        called.append(output)

    monkeypatch.setattr(module, "freeze_layers", freeze)
    destination = tmp_path / "models/spatial"
    with pytest.raises(ValueError, match="budżet grup"):
        module.freeze(root, destination)
    assert not called
    # Odtworzenie pełnego, samospójnego raportu bez zmiany plików historii.
    table = report / "results.parquet"
    pd.DataFrame({"sampler_seed": [40201, 40202], "n_trials": [96, 96]}).to_parquet(
        table, index=False
    )
    manifest = report / "snapshot.json"
    record = json.loads(manifest.read_text())
    record["files"]["results.parquet"] = sha256(table)
    manifest.write_text(json.dumps(record))
    module.freeze(root, destination)
    assert len(called) == 1
    assert verify_snapshot(destination)["metadata"]["selected_seed"] == 40102
    diagnostic = create_snapshot(
        root,
        "corridor-stability",
        {"report": {"flags": {"late_progress": True}}},
        {},
        {},
    )
    with pytest.raises(ValueError, match="diagnostyka"):
        module.freeze(root, destination)
    diagnostic_manifest = diagnostic / "snapshot.json"
    diagnostic_record = json.loads(diagnostic_manifest.read_text())
    diagnostic_record["metadata"]["report"]["flags"]["late_progress"] = False
    diagnostic_manifest.write_text(json.dumps(diagnostic_record))
    model.write_text("changed: true\n")
    with pytest.raises(ValueError, match="model"):
        module.freeze(root, destination)
