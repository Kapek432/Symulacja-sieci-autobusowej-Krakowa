import json
from contextlib import nullcontext
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import pytest
import yaml

from krakbus.calib import batch
from krakbus.calib.batch import calibrate, fit_route, record_failure
from krakbus.calib.route_api import CalibrationAPI
from krakbus.calib.snapshot import verify_snapshot

from .test_calibration_api import context
from .test_registry import registry


def test_batch_optimizes_only_local_coefficients_and_has_low_n_fallback(
    small_net, tmp_path
):
    ctx, _, frozen = context(small_net)
    reg = registry(tmp_path)
    raw = yaml.safe_load(Path("configs/config.yaml").read_text())["calibration"]
    raw["batch"]["default_trials"] = 2
    raw["batch"]["min_observed_events"] = 1
    with CalibrationAPI(ctx, frozen=frozen) as api:
        result = fit_route(api, reg, "A", tmp_path / "fit", raw, {"test": True})
        assert result["status"] == "ok"
        from krakbus.sim.params import load_sim_config

        fitted = load_sim_config(tmp_path / "fit/best.yaml")
        assert asdict(fitted.model.u) == asdict(reg.base.model.u)
        assert fitted.model.day_effect_sd_s == reg.base.model.day_effect_sd_s
        assert fitted.model.gamma == reg.base.model.gamma
        low = {**raw, "batch": {**raw["batch"], "min_observed_events": 10**9}}
        result = fit_route(api, reg, "A", tmp_path / "low", low, {"test": True})
        assert result["status"] == "low_n"
        assert not (tmp_path / "low/study.sqlite3").exists()
        with pytest.raises(ValueError, match="leave-line-out"):
            fit_route(api, reg, "X", tmp_path / "no", raw, {})


def test_any_route_exception_is_recorded_with_traceback(tmp_path):
    try:
        raise RuntimeError("pula padła")
    except RuntimeError as exc:
        result = record_failure(tmp_path, "A", exc)
    assert result["status"] == "failed"
    assert result["error_type"] == "RuntimeError"
    assert result["failure_file"] == "failures/route-A.json"
    stored = json.loads((tmp_path / "failures/route-A.json").read_text())
    assert stored["error"] == "pula padła"
    assert "RuntimeError" in stored["traceback"]
    assert not (tmp_path / "route-A").exists()


def test_calibrate_catches_exceptions_but_not_keyboard_interrupt(tmp_path, monkeypatch):
    reg = tmp_path / "registry"
    reg.mkdir()
    registry(reg)
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    (snapshot / "snapshot.json").write_text("{}")

    def failing(api, registry, route, *args, **kwargs):
        if route == "B":
            raise KeyboardInterrupt
        raise RuntimeError("pula padła")

    monkeypatch.setattr(batch, "fit_route", failing)
    monkeypatch.setattr(
        CalibrationAPI, "from_snapshot", classmethod(lambda *a, **k: nullcontext())
    )
    report = calibrate(snapshot, reg, ["A"], tmp_path / "out")
    record = verify_snapshot(report)
    assert record["metadata"]["attempt"] == "batch"
    assert record["metadata"]["results"][0]["status"] == "failed"
    assert "failures/route-A.json" in record["files"]
    with pytest.raises(KeyboardInterrupt):
        calibrate(snapshot, reg, ["B"], tmp_path / "out-b")


def test_calibrate_keeps_warm_start_and_attempt_in_report(tmp_path, monkeypatch):
    reg = tmp_path / "registry"
    reg.mkdir()
    registry(reg)
    snapshot = tmp_path / "snapshot"
    snapshot.mkdir()
    (snapshot / "snapshot.json").write_text("{}")
    seen = {}

    def fake(api, registry, route, *args, warm_start=None, **kwargs):
        seen[route] = warm_start
        return {"route_id": route, "status": "low_n"}

    monkeypatch.setattr(batch, "fit_route", fake)
    monkeypatch.setattr(
        CalibrationAPI, "from_snapshot", classmethod(lambda *a, **k: nullcontext())
    )
    warm = {"A": {"values": {"eta.scale_s": 9.0}, "source": {"kind": "neighbour"}}}
    report = calibrate(
        snapshot, reg, ["A"], tmp_path / "out", warm_starts=warm, attempt="retry-001"
    )
    record = verify_snapshot(report)
    assert seen == warm
    assert record["metadata"]["attempt"] == "retry-001"
    assert "inputs/warm_start.yaml" in record["files"]


def retry_inputs(small_net, tmp_path):
    from krakbus.calib.fit import RouteSpace

    ctx, _, frozen = context(small_net)
    reg = registry(tmp_path)
    raw = yaml.safe_load(Path("configs/config.yaml").read_text())["calibration"]
    raw["retry"]["default_trials"] = 2
    raw["batch"]["min_observed_events"] = 1
    config, _ = reg.resolve(["A"])
    values = RouteSpace("A").values(config)
    values.update({"eta.df": 7.0, "loop.delta_mean_s": 11.0, "loop.delta_sd_s": 5.0})
    warm = {
        "values": values,
        "source": {"kind": "corridor_median", "routes": ["A"]},
    }
    return ctx, frozen, reg, raw, warm


def test_retry_fit_starts_from_warm_start_and_fixes_other_parameters(
    small_net, tmp_path
):
    ctx, frozen, reg, raw, warm = retry_inputs(small_net, tmp_path)
    with CalibrationAPI(ctx, frozen=frozen) as api:
        result = fit_route(api, reg, "A", tmp_path / "retry", raw, {}, warm_start=warm)
    assert result["status"] == "ok" and result["source"] == "route_retry"
    contract = verify_snapshot(tmp_path / "retry/prepared")["metadata"]["contract"]
    assert contract["parameter_space"] == "route-retry"
    assert contract["warm_start"] == warm["source"]
    assert contract["free_parameters"] == raw["retry"]["free_parameters"]
    route = yaml.safe_load((tmp_path / "retry/route.yaml").read_text())["params"]
    assert route["eta"]["df"] == 7.0 and route["loop"]["delta_mean_s"] == 11.0
    trials = pd.read_parquet(tmp_path / "retry/trials.parquet")
    first = json.loads(trials.params.iloc[0])
    assert set(first) == set(raw["retry"]["free_parameters"])
    assert first["eta.scale_s"] == warm["values"]["eta.scale_s"]


def test_retry_on_validation_line_still_requires_freeze(small_net, tmp_path):
    ctx, frozen, reg, raw, warm = retry_inputs(small_net, tmp_path)
    with (
        CalibrationAPI(ctx, frozen=frozen) as api,
        pytest.raises(ValueError, match="leave-line-out"),
    ):
        fit_route(api, reg, "X", tmp_path / "x", raw, {}, warm_start=warm)
