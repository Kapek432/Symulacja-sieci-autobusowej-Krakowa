from dataclasses import replace

import numpy as np
import pytest

from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.sim.network import build_network
from krakbus.sim.params import SimConfig
from krakbus.viz.scenario_demo import simulate_demo_pair
from tests.sim.conftest import DATE, TRIPS, TZ, make_schedule, zero_model


def test_demo_pair_reuses_noise_and_applies_local_shock():
    small_net = build_network(index_schedule(make_schedule(TRIPS)), DATE, TZ)
    cfg = SimConfig({}, zero_model(min_travel_s=1), "delta", 0)
    shock = SegmentShock("s1", "s2", 21600, 22500, 120)
    pair = simulate_demo_pair(small_net, cfg, ["A"], [shock], 0)
    base, bm = pair["base"]
    changed, cm = pair["plus120"]
    a = base.loc[base.trip_id.eq("A0")].arr_delay_s.to_numpy()
    b = changed.loc[changed.trip_id.eq("A0")].arr_delay_s.to_numpy()
    np.testing.assert_array_equal(a, [0, 0, 0, 0])
    np.testing.assert_array_equal(b, [0, 120, 120, 120])
    assert bm["scenario_pair_id"] == cm["scenario_pair_id"]
    assert bm["model_variant"] == cm["model_variant"] == "chronological-v1"
    assert bm["run_id"] != cm["run_id"]
    assert set(changed.run_id) == {cm["run_id"]}
    assert cm["scenario"]["exposed_events"] == 1
    assert bm["seed"] == cm["seed"] == 0
    with pytest.raises(ValueError, match="chronological"):
        simulate_demo_pair(
            small_net, replace(cfg, model=zero_model()), ["A"], [shock], 0
        )
