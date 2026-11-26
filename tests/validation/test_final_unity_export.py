"""Kontrakt końcowej wizualizacji: bez zmiany czasów i bez upiększania GPS."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

SCRIPT = Path(__file__).parents[2] / "tools/unity/export_final_demo.py"


def module():
    spec = importlib.util.spec_from_file_location("final_demo", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_rejects_departure_before_arrival_or_early_initial_departure():
    check = module().validate_events
    data = pd.DataFrame(
        {
            "trip_id": ["a", "a"],
            "stop_sequence": [1, 2],
            "arr_ts": [0, 10],
            "dep_ts": [1, 11],
            "dep_delay_s": [0, -20],
        }
    )
    check(data)
    with pytest.raises(ValueError):
        check(data.assign(dep_ts=[-1, 11]))
    with pytest.raises(ValueError):
        check(data.assign(dep_delay_s=[-1, 0]))


def test_gps_sampling_preserves_source_times_and_trip_boundaries():
    sample = module().sample_gps
    data = pd.DataFrame(
        {
            "vehicle_id": ["v"] * 6,
            "trip_id": ["a"] * 3 + ["b"] * 3,
            "t": [1, 6, 11, 16, 21, 31],
        }
    )
    result = sample(data)
    assert set(result.t) <= set(data.t)
    assert {11, 16} <= set(result.t)
    assert result.t.is_monotonic_increasing


def test_export_preserves_pair_identity_required_by_unity_switch(tmp_path):
    import json

    from krakbus.sim.params import load_sim_config

    fixture_path = Path(__file__).parents[1] / "viz/test_des_replay.py"
    spec = importlib.util.spec_from_file_location("replay_fixture", fixture_path)
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    events, network, _ = helper.fixture()
    sources = {"selected_model_sha256": "frozen-model", "network_sha256": "network"}
    export = module().export_events
    export(
        events,
        network,
        load_sim_config().model,
        tmp_path,
        "control",
        sources,
        family="city-incident",
    )
    export(
        events,
        network,
        load_sim_config().model,
        tmp_path,
        "incident",
        sources,
        family="city-incident",
    )
    control = json.loads((tmp_path / "control.meta.json").read_text())
    incident = json.loads((tmp_path / "incident.meta.json").read_text())
    assert control["scenario_pair_id"]
    assert control["scenario_pair_id"] == incident["scenario_pair_id"]
    export(
        events,
        network,
        load_sim_config().model,
        tmp_path,
        "reserve",
        sources,
        family="reserve-decision",
    )
    reserve = json.loads((tmp_path / "reserve.meta.json").read_text())
    assert reserve["scenario_pair_id"] != control["scenario_pair_id"]
