"""Niezależny kontrakt stanów śladu i porównywalnych czasów przystankowych."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

SCRIPT = Path(__file__).parents[2] / "tools/unity/audit_final_replay.py"


def module():
    spec = importlib.util.spec_from_file_location("final_replay_audit", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def test_track_gap_boundary_last_duplicate_and_partition(tmp_path):
    rows = pd.DataFrame(
        {
            "vehicle_id": ["v"] * 4,
            "t": [0, 120, 300, 300],
            "visible": [True, True, True, False],
            "layover": [False, True, False, False],
        }
    )
    path = tmp_path / "tracks.jsonl"
    rows.to_json(path, orient="records", lines=True)
    result = module().count_tracks(path, np.array([-1, 0, 119, 120, 299, 300, 301]))
    assert result["sample"].tolist() == [0, 1, 1, 0, 0, 0, 0]
    assert result["gap"].tolist() == [0, 0, 0, 1, 1, 0, 0]
    assert result["hidden"].tolist() == [0, 0, 0, 0, 0, 1, 0]
    assert result[["sample", "gap", "hidden", "outside"]].sum(axis=1).eq(1).all()


def test_raw_lookback_is_inclusive_and_does_not_count_future():
    vp = pd.DataFrame({"vehicle_id": ["a", "a", "b"], "veh_ts": [100, 110, 221]})
    assert module().count_recent(
        vp, np.array([99, 100, 220, 221, 230, 231])
    ).tolist() == [0, 1, 1, 2, 2, 1]


def test_negative_dwell_and_ambiguous_episode_are_excluded():
    sim = pd.DataFrame(
        {
            "trip_id": ["t"] * 4,
            "stop_sequence": [1, 2, 3, 4],
            "stop_id": ["a", "b", "c", "d"],
            "vehicle_id": ["block"] * 4,
            "arr_ts": [0, 10, 20, 30],
            "dep_ts": [0, 12, 22, 30],
        }
    )
    obs = sim.assign(vehicle_id="bus", arr_good=True, dep_good=True)
    obs.loc[1, "dep_ts"] = 9
    obs = pd.concat([obs, obs.iloc[[2]]], ignore_index=True)
    result = module().pair_events(obs, sim)
    assert result["ambiguous_observed_stop_keys"] == 1
    assert result["negative_interior_dwell"] == 1
    assert result["dwell"]["paired"] == 0
    assert result["travel"]["paired"] == 1
