"""Metadane pokazu muszą identyfikować faktyczny wariant modelu."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


@pytest.mark.parametrize("hold", [False, True])
def test_incident_replay_preserves_model_revision(tmp_path, monkeypatch, hold):
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/network_experiments/city_disruptions.py"
    )
    spec = importlib.util.spec_from_file_location("city_disruptions_metadata", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    net = operational_net(starts=(25200,))
    model = zero_model(min_travel_s=1.0, not_before_schedule=hold)
    seen = []

    def positions(events, network, run, *args):
        seen.append(run)
        return pd.DataFrame(), {
            "accepted_trips": 1,
            "rows": 0,
            "vehicles": 1,
            "t_min": 0,
            "t_max": 1,
        }

    monkeypatch.setattr(tool, "build_positions", positions)
    monkeypatch.setattr(tool, "write_replay", lambda *args: None)
    monkeypatch.setattr(
        tool, "to_events", lambda *args: pd.DataFrame({"trip_id": net.trips.index})
    )
    source = tmp_path / "source.json"
    source.write_text("{}")
    out = tmp_path / "out"
    out.mkdir()
    case = ({"id": "P1"}, None, net.trips.index, None, None)
    tool.export_demo(
        net,
        {},
        {"baseline": np.zeros(3), "P1": np.zeros(3)},
        case,
        out,
        source,
        model=model,
    )
    assert len(seen) == 2
    assert all(run["model_variant"] == model.variant for run in seen)
    assert all(run["model"]["not_before_schedule"] is hold for run in seen)
