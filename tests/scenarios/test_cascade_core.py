from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.cascade_core import (
    chain_geometry,
    prepare_trace,
    sample_sources,
    trace_cascade,
)
from krakbus.scenarios.fixed_grid import grid_delays
from krakbus.scenarios.reserve_schedule import materialize_reserve
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


@pytest.mark.parametrize("wait", [False, True])
@pytest.mark.parametrize("selected", [np.array([0, 1, 2, 3]), np.array([0, 2, 3])])
def test_path_matches_full_grid_including_dwell_floor_and_scope_cut(selected, wait):
    net = operational_net(
        starts=(25200, 25500, 25800, 26100), blocks=["a", "a", "a", "b"]
    )
    net.stop_times.loc[3, "arr_s"] = 25400
    model = zero_model(min_travel_s=1, not_before_schedule=wait)
    variants = {m: materialize_reserve(net, model, m)[0] for m in [0.25, 1, 2]}
    inc = np.array(
        [40.0, -200.0, 0.0, 100.0, -30.0, 0.0, -20.0, 90.0, 0.0, 0.0, 0.0, 0.0]
    )
    delta = np.array([0.0, 30.0, -10.0, 0.0])
    ends = pd.Series({"T1": 700.0})
    empty = np.zeros(len(net.stop_times), bool)
    baseline, _ = grid_delays(
        net, variants, selected, inc, delta, ends, model, empty, [0]
    )
    prepared = prepare_trace(net, variants, selected, model)
    for row in [0, 1, 6, 7, 9]:
        hit = empty.copy()
        hit[row] = True
        full, _ = grid_delays(
            net, variants, selected, inc, delta, ends, model, hit, [0, 300]
        )
        result, effects = trace_cascade(
            net,
            variants,
            selected,
            baseline[:, 0],
            inc,
            delta,
            model,
            row,
            prepared=prepared,
        )
        expected = full[:, 1] - full[:, 0]
        first = net.trips.row_start.to_numpy(int)
        last = first + net.trips.n_rows.to_numpy(int) - 1
        for i, m in enumerate(variants):
            for threshold in [10, 30, 60]:
                affected = [
                    p
                    for p in selected
                    if np.nanmax(expected[i, first[p] : last[p] + 1]) >= threshold
                ]
                actual = result.loc[
                    result.factor.eq(m) & result.threshold_s.eq(threshold)
                ].iloc[0]
                assert actual["size"] == len(affected)
            for p, value in effects.items():
                assert np.isclose(
                    value[i], np.nanmax(expected[i, first[p] : last[p] + 1]), atol=1e-6
                )
        zero, _ = trace_cascade(
            net,
            variants,
            selected,
            baseline[:, 0],
            inc,
            delta,
            model,
            row,
            amplitude=0,
            prepared=prepared,
        )
        assert zero["size"].eq(0).all()


def test_sampling_is_by_distinct_course_and_prefix_reproducible():
    net = operational_net(starts=(25200, 25800, 26400))
    panel, counts = sample_sources(net, net, ["A"], seed=3401, count=3)
    again, _ = sample_sources(net, net, ["A"], seed=3401, count=3)
    pd.testing.assert_frame_equal(panel, again)
    assert panel.trip_id.nunique() == 3 and panel.source_index.tolist() == [0, 1, 2]
    assert panel.capacity.eq(1).all()
    assert panel.boundary_kind.eq("service_end").all()
    assert counts == {"eligible_courses": 3, "eligible_events": 6, "sampled_courses": 3}
    with pytest.raises(ValueError, match="za mało"):
        sample_sources(net, net, ["A"], seed=3401, count=4)


def test_branching_graph_refused_and_boundary_kind_distinguishes_cut():
    net = operational_net(starts=(25200, 25500, 25800), blocks=["a"] * 3)
    child, capacity, kind = chain_geometry(net, np.array([0, 2]))
    assert child[0] == -1 and capacity[0] == 1 and kind[0] == "scope_cut"
    assert kind[2] == "service_end"
    bad = replace(net, trips=net.trips.assign(prev_trip=[None, "T0", "T0"]))
    with pytest.raises(ValueError, match="łańcuchów"):
        chain_geometry(bad, np.arange(3))
