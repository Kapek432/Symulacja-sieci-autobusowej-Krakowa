"""Prognozy przestrzenne powstają bez obserwacji ocenianego dnia."""

import importlib.util
from dataclasses import replace
from pathlib import Path

import pandas as pd
import pytest
import yaml

from krakbus.calib.empirical_boundary import EmpiricalBoundary
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import verify_snapshot

from .test_calibration_api import context
from .test_registry import registry


def test_daily_predictions_resume_and_assemble_without_future_observations(
    small_net, tmp_path, monkeypatch
):
    file = (
        Path(__file__).resolve().parents[2] / "tools/calibration/run_final_spatial.py"
    )
    spec = importlib.util.spec_from_file_location("final_spatial", file)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    models = tmp_path / "models"
    models.mkdir()
    registry(models)
    for name in ["global.yaml", "groups.yaml"]:
        p = models / name
        raw = yaml.safe_load(p.read_text())
        roles = raw["calibration"] if name == "global.yaml" else raw["grouping"]
        roles["excluded_routes"] = ["B"]
        p.write_text(yaml.safe_dump(raw))
    reg = ModelRegistry.load(models)
    ctx, _, _ = context(small_net)
    ctx.end_delays = {
        small_net.service_date: pd.Series({"A0": 10.0, "A1": 20.0, "A2": 30.0})
    }
    bank = EmpiricalBoundary.from_context(ctx, ["A"], ["B"], reg.assignments)
    days = ["2026-10-15", "2026-10-16"]
    split = {"calib": [small_net.service_date], "valid": days}
    provenance = {"training_snapshot_sha256": "training-only"}
    original_read = pd.read_parquet

    def read(path, *args, **kwargs):
        assert "raw/events" not in str(path)
        return original_read(path, *args, **kwargs)

    monkeypatch.setattr(pd, "read_parquet", read)
    parts = []
    for day in days:
        net = replace(small_net, service_date=day)
        parts.append(
            module.predict_day(
                net, reg, bank, [1, 2], tmp_path / "parts", split, provenance
            )
        )
    prediction = module.assemble(
        parts, reg, split, [1, 2], tmp_path / "prediction", provenance
    )
    metadata = verify_snapshot(prediction)["metadata"]
    assert metadata["model_hashes"] == reg.hashes
    assert metadata["split"] == split
    events = pd.read_parquet(prediction / "events.parquet")
    assert set(events.service_date) == set(days)
    assert set(events.replication) == {1, 2}
    assert set(events.route_id) == {"B"}
    assert not (prediction / "observed.parquet").exists()
    monkeypatch.setattr(
        module, "predict", lambda *a: pytest.fail("powtórzono gotowy dzień")
    )
    net = replace(small_net, service_date=days[0])
    assert (
        module.predict_day(
            net, reg, bank, [1, 2], tmp_path / "parts", split, provenance
        )
        == parts[0]
    )
    with pytest.raises(ValueError, match="inna prognoza"):
        module.predict_day(
            net, reg, bank, [3, 4], tmp_path / "parts", split, provenance
        )
    (parts[1] / "events.parquet").write_bytes(b"zmienione zdarzenia")
    with pytest.raises(ValueError, match="SHA"):
        module.assemble(parts, reg, split, [1, 2], tmp_path / "prediction", provenance)
