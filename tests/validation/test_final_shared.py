"""Korelacja wspólnych odcinków wymaga wspólnego wsparcia i kontroli poziomów."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest


def module():
    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_shared.py"
    spec = importlib.util.spec_from_file_location("final_shared", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_within_segment_control_removes_spurious_pooled_correlation():
    tool = module()
    segments = np.repeat(np.arange(4), 10)
    time = np.tile(np.arange(10), 4)
    # Poziom odcinka daje pozorną dodatnią korelację, w czasie zależność jest ujemna.
    x = 1000 * segments + time
    y = 1000 * segments - time
    pooled, within = tool.pair_statistics(x, y, segments, time)
    assert pooled["correlation"] > 0.99
    assert within["correlation"] == pytest.approx(-1)
    assert within["n_cells"] == 40
    assert within["residual_df"] == 36


def test_small_or_constant_support_is_not_zero_correlation():
    tool = module()
    pooled, within = tool.pair_statistics(
        np.ones(40), np.ones(40), np.zeros(40, int), np.arange(40)
    )
    assert pooled["status"] == "constant"
    assert within["status"] == "constant"
    assert np.isnan(pooled["correlation"])
    pooled, within = tool.pair_statistics(
        np.arange(20), np.arange(20), np.arange(20), np.arange(20)
    )
    assert pooled["status"] == "insufficient_support"
    assert within["status"] == "insufficient_support"


def test_pair_selection_uses_calib_support_and_all_eligible_pairs():
    import pandas as pd

    tool = module()
    rows = []
    for a, b, days in [("A", "B", 3), ("A", "C", 2), ("B", "C", 3)]:
        for day in range(days):
            rows.append(
                {
                    "route_a": a,
                    "route_b": b,
                    "day": str(day),
                    "n_cells": 30,
                    "n_windows": 10,
                }
            )
    result = tool.choose_pairs(pd.DataFrame(rows))
    assert set(zip(result.route_a, result.route_b)) == {("A", "B"), ("B", "C")}


def test_cells_match_direction_and_planned_window_and_average_trips():
    import pandas as pd

    tool = module()
    inc = pd.DataFrame(
        {
            "stop_id": ["s1", "s1", "s1", "s2", "s1"],
            "to_stop": ["s2", "s2", "s2", "s1", "s2"],
            "window": [1, 1, 1, 1, 2],
            "route_id": ["A", "A", "B", "B", "B"],
        }
    )
    cells, codes, counts = tool.cell_layout(inc)
    means = np.bincount(codes, weights=[10, 30, 50, 999, 999]) / counts
    joined = tool.cooccurrences(cells)
    assert len(joined) == 1
    assert means[joined.cell_id_a.iloc[0]] == 20
    assert means[joined.cell_id_b.iloc[0]] == 50


def test_absent_pair_keeps_missing_status_in_both_methods():
    import pandas as pd

    tool = module()
    tool._CACHE["pairs"] = pd.DataFrame({"route_a": ["A"], "route_b": ["B"]})
    result = tool.score_values([], np.array([], int), np.array([], int), {}, "gps", -1)
    assert set(result.method) == {"calib_centred", "within_segment"}
    assert result.status.eq("insufficient_support").all()
    assert result.correlation.isna().all()
    assert result.n_cells.eq(0).all()
