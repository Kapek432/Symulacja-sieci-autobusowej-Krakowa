from pathlib import Path

import numpy as np


def test_dispatch_forecast_is_independent_of_future_events(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[2] / "tools/m6"))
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
