"""Stabilność Monte Carlo zachowuje skrajne wyniki i odniesienie 1000 losowań."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd


def test_mc_error_uses_all_predictions_including_extreme_value():
    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_mc.py"
    spec = importlib.util.spec_from_file_location("final_mc", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    observed = pd.DataFrame({"route_id": ["A", "A"], "arr_delay_s": [0.0, 0.0]})
    result = tool.stability(
        observed, np.array([2.0, 200000.0]), 2, np.array([2.0, 2.0])
    )
    assert result.iloc[0].mc_mae_s == 49999.5
    assert result.iloc[0].prediction_rmse_s > 70000


def test_observation_rows_follow_original_network_order_not_sorted_plan():
    from tests.sim.operational_fixtures import operational_net

    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_mc.py"
    spec = importlib.util.spec_from_file_location("mc_rows", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    net = operational_net(starts=tuple(range(18000, 18000 + 11 * 600, 600)))
    observed = net.stop_times.iloc[[6, 30]][["trip_id", "stop_sequence"]].assign(
        service_date=net.service_date
    )
    np.testing.assert_array_equal(tool.observation_rows(net, observed), [6, 30])
