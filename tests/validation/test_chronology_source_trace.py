"""Dowód źródłowy odróżnia zmianę etykiety kursu od ruchu pojazdu."""

import importlib.util
from pathlib import Path

import pandas as pd


def test_raw_trace_detects_sequence_reset_and_stationary_departure_boundary():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/reports/publish_final_chronology_audit.py"
    )
    spec = importlib.util.spec_from_file_location("trace_audit", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    raw = pd.DataFrame(
        {
            "veh_ts": [100, 110, 120, 130],
            "trip_id": ["b", "b", "a", "b"],
            "current_stop_sequence": [1, 18, 19, 1],
            "current_status": [1, 2, 1, 2],
            "lat": [50.0, 50.0, 50.0, 50.01],
            "lon": [20.0, 20.0, 20.0, 20.01],
        }
    )
    case = pd.Series(
        {
            "trip_id": "b",
            "prev_trip": "a",
            "stop_sequence": 1,
            "prev_sequence": 19,
            "next_dep_ts": 100,
            "previous_arr_ts": 120,
        }
    )
    proof = tool.source_evidence(raw, case)
    assert proof["departure_report_present"]
    assert proof["arrival_report_present"]
    assert proof["next_trip_sequence_decreases"] == 1
    assert proof["next_report_displacement_m"] == 0
    assert proof["raw_time_conflicts"] == 0
