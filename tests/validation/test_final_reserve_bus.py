"""Końcowa decyzja rezerwy nie korzysta z przyszłych wyników symulacji."""

import importlib.util
from pathlib import Path

import numpy as np

from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_future_arrivals_change_evaluation_but_not_dispatch_choices(monkeypatch):
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/run_final_reserve_bus.py"
    )
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_reserve_bus", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    starts = tuple(
        61200 + offset for offset in [-600, 240, 4200, -300, 180, 4200, -120, 720, 4200]
    )
    net = operational_net(starts=starts)
    net.trips["route_id"] = np.repeat(["124", "300", "708"], 3)
    model = zero_model(min_travel_s=1, not_before_schedule=True)
    delay = np.zeros(len(net.stop_times))
    # Trwający poprzednik 300 ma już zaobserwowany późny odjazd.
    # Prognoza końca wynika z tego odjazdu i pozostałej jazdy planowej.
    net.stop_times.loc[11, ["arr_s", "dep_s"]] = 61200 + 180
    net.trips.loc["T3", "end_s"] = 61200 + 180
    net.trips.loc["T4", "prev_trip"] = "T3"
    delay[9:15] = 120
    services = {
        route: np.arange(i * 3, i * 3 + 3)
        for i, route in enumerate(["124", "300", "708"])
    }
    rows, forecasts = tool.evaluate(net, model, delay, services, 60101)
    actual = net.stop_times.arr_s.to_numpy() + delay
    revised = np.where(actual > 61200, delay + 900, delay)
    updated, updated_forecasts = tool.evaluate(net, model, revised, services, 60101)
    assert forecasts == updated_forecasts
    assert [(row["reaction_min"], row["policy"], row["route"]) for row in rows] == [
        (row["reaction_min"], row["policy"], row["route"]) for row in updated
    ]
    first = [row for row in rows if row["reaction_min"] == 2]
    assert [row["route"] for row in first] == [None, "300", "124"]
    assert len(rows) == 9
    assert first[1]["extra_departures"] == first[2]["extra_departures"] == 1
    assert first[0]["extra_departures"] == 0
    assert first[1]["mean_wait_s"] <= first[0]["mean_wait_s"]
    assert first[2]["mean_wait_s"] <= first[0]["mean_wait_s"]
