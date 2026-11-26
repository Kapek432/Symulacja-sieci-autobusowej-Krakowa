"""Audyt rozdziela odwrócenia punktowe, przedziały niepewności i błąd arytmetyki."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest


def module():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/audit_final_chronology.py"
    )
    spec = importlib.util.spec_from_file_location("chronology_audit", path)
    tool = importlib.util.module_from_spec(spec)
    with pytest.MonkeyPatch.context() as context:
        context.syspath_prepend(str(path.parent))
        spec.loader.exec_module(tool)
    return tool


def test_uncertainty_intervals_distinguish_point_reversal_from_contradiction():
    tool = module()
    f = pd.DataFrame(
        {
            "reserve_s": [300, 300, 300],
            "dep_delay_s": [290, 240, 300],
            "end_delay_s": [600, 600, 600],
            "previous_arr_ts": [1000, 1000, 1000],
            "next_dep_ts": [990, 940, 1000],
            "previous_arr_unc": [10, 10, 10],
            "next_dep_unc": [20, 20, 20],
        }
    )
    result = tool.classify_timing(f)
    assert result.timing_status.tolist() == [
        "uncertainty_overlap",
        "disjoint_intervals",
        "ordered",
    ]
    assert result.interval_gap_s.tolist() == [20, -30, 30]


def test_timestamp_arithmetic_mismatch_is_not_hidden_as_noise():
    tool = module()
    f = pd.DataFrame(
        {
            "reserve_s": [300],
            "dep_delay_s": [100],
            "end_delay_s": [300],
            "previous_arr_ts": [1000],
            "next_dep_ts": [1200],
            "previous_arr_unc": [10],
            "next_dep_unc": [10],
        }
    )
    with pytest.raises(ValueError, match="arytmet"):
        tool.classify_timing(f)


def test_endpoint_evidence_selects_first_good_arrival_and_last_good_departure():
    tool = module()
    raw = pd.DataFrame(
        {
            "service_date": ["d"] * 4,
            "trip_id": ["a"] * 4,
            "stop_sequence": [1] * 4,
            "arr_ts": [10, 20, 30, 40],
            "dep_ts": [11, 21, 31, 41],
            "arr_good": [False, True, True, False],
            "dep_good": [True, True, False, False],
            "arr_delay_s": [0, 1, 2, 3],
            "dep_delay_s": [0, 1, 2, 3],
            "arr_unc": [1] * 4,
            "dep_unc": [2] * 4,
            "lat": [50.0] * 4,
            "lon": [20.0] * 4,
            "trip_remapped": [False] * 4,
        }
    )
    arrival = tool.endpoint_evidence(raw, "arr")
    departure = tool.endpoint_evidence(raw, "dep")
    assert arrival.arr_ts.tolist() == [20]
    assert departure.dep_ts.tolist() == [21]
