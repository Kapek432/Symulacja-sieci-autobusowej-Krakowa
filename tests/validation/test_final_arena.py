"""Transfer parametrów nowej linii nie zmienia modeli istniejących linii."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

from krakbus.sim.params import RouteParams
from tests.sim.conftest import zero_model


def test_bundles_preserve_original_routes_and_require_local_donors(monkeypatch):
    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_arena.py"
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_arena", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    source = zero_model(min_travel_s=1, not_before_schedule=True)
    local = RouteParams(source.drift_s_per_min, source.eta, source.loop)
    from dataclasses import replace

    base = replace(source, routes={"124": local, "139": local})
    registry = SimpleNamespace(groups={"frequent": local})
    bundles = tool.bundles_for(
        base, registry, {"124": "route", "139": "route"}, "ARENA"
    )
    assert set(bundles) == {"frequent", "124", "139"}
    assert set(base.routes) == {"124", "139"}
    assert all(
        model.routes["124"] is local and model.routes["139"] is local
        for model in bundles.values()
    )
    assert bundles["frequent"].routes["ARENA"] is local
    with pytest.raises(ValueError, match="lokalnego"):
        tool.bundles_for(base, registry, {"124": "group", "139": "route"}, "ARENA")


def test_full_rejects_smoke_claim_with_missing_day_partitions(tmp_path, monkeypatch):
    import json

    from krakbus.calib.snapshot import sha256
    from krakbus.validation.artifacts import open_run

    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_arena.py"
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_arena_gate", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    identity = {"mode": "smoke", "days": ["2026-11-07"], "seeds": [60101, 60102]}
    output = tmp_path / "smoke"
    open_run(output, identity, resume=False)
    (output / "checks.json").write_text(
        json.dumps(
            {
                "complete": True,
                "partitions": [],
                "run_sha256": sha256(output / "run.json"),
            }
        )
    )
    with pytest.raises(ValueError, match="smoke"):
        tool.require_smoke({**identity, "mode": "full"}, output)


def test_public_report_refuses_technical_smoke(tmp_path):
    from krakbus.validation.artifacts import open_run

    path = Path(__file__).resolve().parents[2] / "tools/reports/publish_final_arena.py"
    spec = importlib.util.spec_from_file_location("final_arena_report", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    output = tmp_path / "smoke"
    open_run(output, {"mode": "smoke"}, resume=False)
    with pytest.raises(ValueError, match="full"):
        tool.publish(output)
