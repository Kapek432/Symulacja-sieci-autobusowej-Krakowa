"""Rozszerzenie budżetu zachowuje pierwotne fity i jest skończoną decyzją."""

import importlib.util
import json
from pathlib import Path

import pytest

from krakbus.calib.snapshot import create_snapshot, verify_snapshot


def test_refinement_copies_completed_studies_without_changing_sources(tmp_path):
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/refine_final_corridor.py"
    )
    spec = importlib.util.spec_from_file_location("refinement", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name in ["training", "worker", "cohort-inputs", "raw-inputs", "observations"]:
        (tmp_path / name).mkdir()
    report = {"flags": {"late_progress": True, "global_parameter_spread": True}}
    create_snapshot(tmp_path, "corridor-stability", {"report": report}, {}, {})
    for seed in [40101, 40102]:
        fit = tmp_path / "corridor" / f"seed-{seed}"
        fit.mkdir(parents=True)
        (fit / "result.json").write_text(json.dumps({"n_trials": 128}))
        (fit / "study.sqlite3").write_bytes(b"immutable-finished-study")
        create_snapshot(fit, "prepared", {}, {}, {})
    target = module.prepare(tmp_path)
    assert target == tmp_path / "refinement-256"
    assert (target / "worker").resolve() == (tmp_path / "worker").resolve()
    study = target / "corridor/seed-40101/study.sqlite3"
    study.write_bytes(b"continued-study")
    assert (
        tmp_path / "corridor/seed-40101/study.sqlite3"
    ).read_bytes() == b"immutable-finished-study"
    module.prepare(tmp_path)
    assert study.read_bytes() == b"continued-study"
    metadata = verify_snapshot(target / "decision")["metadata"]
    assert metadata["trials_per_restart"] == 256
    assert metadata["maximum_additional_trials_per_restart"] == 128
    source = tmp_path / "corridor/seed-40102/result.json"
    source.write_text(json.dumps({"n_trials": 127}))
    with pytest.raises(ValueError, match="128"):
        module.prepare(tmp_path)
