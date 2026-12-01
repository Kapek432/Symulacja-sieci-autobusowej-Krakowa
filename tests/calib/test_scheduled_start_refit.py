"""Przyszła ocena nie może po cichu zmienić przypiętego manifestu dób."""

import importlib.util
from pathlib import Path

import pytest

from krakbus.calib.snapshot import verify_snapshot


def test_evaluation_spec_is_frozen_and_rejects_changed_inputs(tmp_path, monkeypatch):
    script = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/refit_scheduled_start.py"
    )
    spec = importlib.util.spec_from_file_location("scheduled_refit_tool", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    monkeypatch.setattr(module, "ROOT", tmp_path)
    source = tmp_path / "configs/experiments/city-20261107/city-evaluation.json"
    source.parent.mkdir(parents=True)
    source.write_text('{"held_out": {"2026-10-28": {}}}\n')
    protocol = {
        "snapshot_sha256": "training",
        "worker_sha256": "worker",
        "model_variant": "scheduled-start-v2",
    }
    output = tmp_path / "run"
    artifact = module.freeze_evaluation(output, protocol)
    assert (
        verify_snapshot(artifact)["metadata"]["model_variant"]
        == protocol["model_variant"]
    )
    assert module.freeze_evaluation(output, protocol) == artifact
    source.write_text('{"held_out": {"2026-11-04": {}}}\n')
    with pytest.raises(ValueError):
        module.freeze_evaluation(output, protocol)
