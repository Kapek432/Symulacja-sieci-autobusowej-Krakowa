from pathlib import Path

import numpy as np


def test_dispatch_forecast_is_independent_of_future_events(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "tools/network_experiments")
    )
    from reserve_bus import DECISION, _forecast

    first = np.array([0, 2, 4])
    last = first + 1
    previous = np.array([-1, -1, 1])
    scheduled = DECISION + np.array([-1200, -1100, -600, 200, 300, 800])
    arrivals = scheduled + np.array([0, 0, 60, 200, 500, 500])
    positions = np.array([0, 2])
    minimum = np.full(3, 120)

    snapshot = _forecast(
        positions,
        first,
        last,
        previous,
        arrivals,
        arrivals,
        scheduled,
        scheduled,
        minimum,
    )
    revised = np.where(arrivals > DECISION, arrivals + 900, arrivals)
    updated = _forecast(
        positions,
        first,
        last,
        previous,
        revised,
        revised,
        scheduled,
        scheduled,
        minimum,
    )

    assert snapshot == updated
    assert snapshot["next_s"] == DECISION + 380
    assert snapshot["delay_s"] == 80


def test_later_launch_excludes_departures_too_close_to_reserve(monkeypatch):
    monkeypatch.syspath_prepend(
        str(Path(__file__).resolve().parents[2] / "tools/network_experiments")
    )
    from reserve_bus import DECISION, _choose, _measure

    snapshot = {
        "124": {
            "previous_s": DECISION - 300,
            "next_s": DECISION + 360,
            "delay_s": 0,
            "gap_s": 660,
        },
        "300": {
            "previous_s": DECISION - 120,
            "next_s": DECISION + 300,
            "delay_s": 120,
            "gap_s": 420,
        },
    }
    assert _choose(snapshot, DECISION + 120)["delay"] == "300"
    assert _choose(snapshot, DECISION + 300) == {
        "control": None,
        "delay": "124",
        "gap": "124",
    }
    assert _choose(snapshot, DECISION + 600)["gap"] is None

    departures = {"124": DECISION + np.array([-300, 280, 900, 3600])}
    control = _measure(departures, None, DECISION + 300)
    late = _measure(departures, "124", DECISION + 300)
    assert not late["split_actual_gap"]
    assert late["worst_gap_s"] == control["worst_gap_s"]
    assert late["mean_wait_s"] < control["mean_wait_s"]
