"""Rankingi zachowują remisy i brak korelacji dla stałego predyktora."""

import importlib.util
from pathlib import Path

import numpy as np


def test_rank_correlation_handles_ties_and_constant_predictor():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/reports/final_disruption_rankings.py"
    )
    spec = importlib.util.spec_from_file_location("rankings", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    assert np.isclose(tool.rank_correlation([1, 1, 3], [1, 1, 3]), 1)
    assert np.isnan(tool.rank_correlation([1, 1, 1], [2, 3, 4]))
