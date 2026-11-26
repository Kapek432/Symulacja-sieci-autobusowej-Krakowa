"""Diagnostyka budżetu i granic nie traktuje późnej poprawy jako dowodu zbieżności."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd


def test_last_trial_improvement_is_reported_and_log_bounds_use_log_scale():
    path = (
        Path(__file__).resolve().parents[2] / "tools/reports/final_fit_diagnostics.py"
    )
    spec = importlib.util.spec_from_file_location("final_fit_diagnostics", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    trials = pd.DataFrame(
        {"number": range(64), "state": ["COMPLETE"] * 64, "value": [10.0] * 63 + [1.0]}
    )
    result, curve = tool.history_stats(trials)
    assert result["best_trial"] == 63
    assert result["late_improvement_pct"] == 90
    assert result["late_progress"]
    assert curve[-1] == 1
    assert np.isclose(
        tool.bound_position(10, {"low": 1, "high": 100, "log": True}), 0.5
    )
