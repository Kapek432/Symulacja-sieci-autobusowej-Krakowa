"""Weryfikuje zmianę punktu startowego bez zmiany zamrożonych warstw."""

import importlib.util
from pathlib import Path

import pytest

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot


def runner():
    path = (
        Path(__file__).resolve().parents[2] / "tools/calibration/retry_final_locals.py"
    )
    spec = importlib.util.spec_from_file_location("final_retry", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_candidate_changes_only_two_local_start_parameters(tmp_path):
    module = runner()
    source = Path(__file__).resolve().parents[2] / "configs/final/v1/spatial"
    previous = ModelRegistry.load(source)
    source_hash = sha256(source / "snapshot.json")
    output = module.candidate_registry(source, tmp_path / "initial")
    candidate = ModelRegistry.load(output)
    assert candidate.hashes == previous.hashes
    assert sha256(source / "snapshot.json") == source_hash
    assert candidate_registry_params(candidate) == (60.0, 60.0)
    for route in ["290", "608"]:
        before, _ = previous.resolve([route])
        after, _ = candidate.resolve([route])
        first, second = before.model.routes[route], after.model.routes[route]
        assert first.drift_s_per_min == second.drift_s_per_min
        assert first.eta == second.eta
        assert first.loop.l_min_s == second.loop.l_min_s
    assert module.candidate_registry(source, output) == output
    verify_snapshot(output)


def candidate_registry_params(registry):
    model, _ = registry.resolve(["608"])
    params = model.model.routes["608"].loop
    return params.delta_mean_s, params.delta_sd_s


def test_publish_refuses_one_failed_restart(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    module = runner()
    base = tmp_path / "local-fits/registry"
    create_snapshot(base.parent, base.name, {"accepted_routes": ["179"]}, {}, {})
    monkeypatch.setattr(
        module.ModelRegistry, "load", lambda *a: SimpleNamespace(hashes={})
    )
    monkeypatch.setitem(
        sys.modules,
        "run_final_locals",
        SimpleNamespace(select=lambda *a: ([], [{"status": "needs_retry"}])),
    )
    with pytest.raises(ValueError, match="nieukończone"):
        module.publish(tmp_path, {"290": {}}, tmp_path / "new")
    assert not (tmp_path / "new").exists()
