"""Szczegółowa ocena zachowuje wspólne przyjazdy i poprawne ważenie błędów."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def module():
    path = (
        Path(__file__).resolve().parents[2] / "tools/calibration/run_final_detailed.py"
    )
    spec = importlib.util.spec_from_file_location("final_detailed", path)
    tool = importlib.util.module_from_spec(spec)
    with pytest.MonkeyPatch.context() as context:
        context.syspath_prepend(str(path.parent))
        spec.loader.exec_module(tool)
    return tool


def test_strata_weight_events_not_group_rmse_and_keep_terminal_position():
    tool = module()
    meta = pd.DataFrame(
        {
            "route_id": ["A", "A", "B"],
            "direction_id": ["0", "0", "1"],
            "hour": [8, 8, 9],
            "position": [0.0, 0.5, 1.0],
        }
    )
    scores = tool.strata_scores(meta, np.array([0.0, 10.0, 20.0]))
    overall = scores.loc[scores.kind.eq("all")].iloc[0]
    assert overall.rmse_s == pytest.approx(np.sqrt(500 / 3))
    assert overall.mae_s == 10
    assert scores.loc[scores.kind.eq("position"), "cell"].tolist() == ["0", "2", "4"]


def test_quality_masks_separate_endpoint_and_trip_sensitivity():
    tool = module()
    meta = pd.DataFrame(
        {
            "service_date": ["d"] * 4,
            "trip_id": ["a", "a", "b", "c"],
            "stop_sequence": [1, 2, 1, 1],
        }
    )
    suspect = pd.DataFrame(
        {
            "service_date": ["d"],
            "prev_trip": ["a"],
            "prev_sequence": [2],
            "trip_id": ["b"],
            "timing_status": ["disjoint_intervals"],
        }
    )
    masks = tool.quality_masks(meta, suspect)
    assert masks["all"].tolist() == [True] * 4
    assert masks["without_reversed_arrivals"].tolist() == [True, False, True, True]
    assert masks["without_reversed_trips"].tolist() == [False, False, False, True]
    assert masks["without_disjoint_trips"].tolist() == [False, False, False, True]
