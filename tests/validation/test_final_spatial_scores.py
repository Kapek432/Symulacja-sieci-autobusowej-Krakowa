"""Ocena przestrzenna używa tego samego banku startów i zakresu kursów dla obu modeli."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_local_forecasts_use_shared_training_bank_and_selected_routes(monkeypatch):
    path = (
        Path(__file__).resolve().parents[2] / "tools/calibration/score_final_spatial.py"
    )
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_spatial_scores", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    net = operational_net()
    cfg = SimpleNamespace(model=zero_model())
    from krakbus.sim.params import SimConfig

    cfg = SimConfig({}, cfg.model, "zero", 0)
    seen = []
    ends = pd.Series({"previous": 120.0})

    class Bank:
        def draw(self, network, routes, seed):
            assert network is net and routes == ["A"]
            seen.append(("bank", seed))
            return ends

    def simulate(network, config, routes, seed, boundary, variant):
        assert config.boundary == "observed"
        assert boundary is ends and routes == ["A"] and variant == "m3"
        seen.append(("simulate", seed))
        return pd.DataFrame({"arr_delay_s": [0.0]})

    monkeypatch.setattr(tool, "simulate_variant", simulate)
    frames = list(tool.local_frames(net, cfg, ["A"], Bank(), [60101, 60102]))
    assert len(frames) == 2
    assert seen[0][1] == seen[1][1] and seen[2][1] == seen[3][1]
    assert seen[0][1] != seen[2][1]


def test_report_refuses_missing_evaluation_days(tmp_path):
    import pytest

    from krakbus.validation.artifacts import open_run

    path = (
        Path(__file__).resolve().parents[2] / "tools/reports/publish_final_spatial.py"
    )
    spec = importlib.util.spec_from_file_location("final_spatial_report", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    source = tmp_path / "scores"
    open_run(source, {"days": {"2026-11-07": "test"}}, resume=False)
    with pytest.raises(ValueError, match="brak"):
        tool.publish(source)


def test_report_compares_counts_by_values_not_nullable_dtype():
    import pytest

    path = (
        Path(__file__).resolve().parents[2] / "tools/reports/publish_final_spatial.py"
    )
    spec = importlib.util.spec_from_file_location("spatial_counts", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    counts = pd.DataFrame(
        {
            "spatial": pd.array([10], dtype="Int64"),
            "local_matched": pd.array([10], dtype="Int64"),
            "schedule": pd.array([10], dtype="Int64"),
        },
        index=pd.Index(["123"], name="route_id"),
    )
    status = pd.DataFrame({"route_id": ["123"], "n_gps": [10]})
    tool.check_counts(counts, status)
    with pytest.raises(ValueError, match="próba"):
        tool.check_counts(counts, status.assign(n_gps=11))
