"""Końcowy eksperyment 301 rozdziela punktualność i rzeczywistą godzinę przyjazdu."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from tests.sim.operational_fixtures import operational_net


def test_shifted_plan_can_be_more_punctual_but_arrive_later(monkeypatch):

    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/run_final_buffer_301.py"
    )
    monkeypatch.syspath_prepend(str(path.parents[1] / "network_experiments"))
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_buffer_301", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    net = operational_net(starts=(54000, 54600), blocks=["b", "b"])
    net.trips["route_id"] = "301"
    changed = module.reserve(net, 5, {"window_s": [54000, 68400]})
    shift = changed.stop_times.arr_s.to_numpy() - net.stop_times.arr_s.to_numpy()
    np.testing.assert_array_equal(shift, [0, 0, 0, 300, 300, 300])
    control = np.full(6, 120.0)
    own = np.array([120, 120, 120, 100, 100, 100])
    result = module.score(net, changed, own, control)
    assert result["mean_late_s"] == 110
    assert result["actual_arrival_change_s"] == 140
    assert result["plan_arrival_shift_s"] == 150
    assert result["mean_late_change_s"] == -10
    pd.testing.assert_series_equal(
        changed.trips.layover_in_s,
        changed.trips.start_s - changed.trips.prev_trip.map(changed.trips.end_s),
        check_names=False,
    )
