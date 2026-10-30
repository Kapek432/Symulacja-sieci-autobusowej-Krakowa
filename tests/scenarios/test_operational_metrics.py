from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.scenarios.frequency import variant_plan
from krakbus.scenarios.protocol import MetricSettings
from krakbus.sim.noise import draw_noise
from krakbus.sim.operational import operational_events, run_operational
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def fixture():
    from krakbus.scenarios.operational_metrics import prepare_regions
    from krakbus.sim.holding import HoldPoint

    net = operational_net(starts=(18000, 18060, 18180))
    model = zero_model(min_travel_s=1.0)
    result = run_operational(net, np.arange(3), draw_noise(net, model, 1), model, {})
    events = operational_events(net, np.arange(3), result, "test", 1).assign(
        replication=0, variant="baseline"
    )
    regions = prepare_regions(net, (HoldPoint("A", "0", "s1"),))
    return net, result, events, regions


def test_arrival_waiting_ignores_same_stop_holding():
    from krakbus.scenarios.operational_metrics import score_operational

    net, result, events, regions = fixture()
    settings = MetricSettings(min_n=2, min_headway_s=1)
    first = score_operational(
        events, variant_plan(net), regions, result.decisions, settings
    )
    events.loc[events.stop_id.eq("s1"), "dep_delay_s"] += 30
    events.loc[events.stop_id.eq("s1"), "dep_ts"] += 30
    second = score_operational(
        events, variant_plan(net), regions, result.decisions, settings
    )
    a = first.query("scope_id == 'control:0:s1' and metric == 'waiting_s'").iloc[0]
    b = second.query("scope_id == 'control:0:s1' and metric == 'waiting_s'").iloc[0]
    assert a.value == b.value == 50.0


def test_downstream_regions_are_frozen_and_directional():
    _net, _, _, regions = fixture()
    rows = regions.loc[regions.scope_id.eq("downstream:0:s1:1")]
    assert set(rows.stop_sequence) == {3}
    assert set(rows.n_available) == {1}
    assert not regions.scope_id.str.startswith("downstream:1").any()


def test_short_pattern_missing_day_preserves_grid():
    from krakbus.scenarios.operational_metrics import score_operational

    net, result, events, regions = fixture()
    # Keep the frozen region identity but remove its membership for this day.
    other = regions.loc[regions.scope_id.eq("downstream:0:s1:1")].assign(
        service_date="2026-10-15"
    )
    selected = regions.loc[~regions.scope_id.eq("downstream:0:s1:1")]
    table = score_operational(
        events,
        variant_plan(net),
        pd.concat([selected, other]),
        result.decisions,
        MetricSettings(min_n=2, min_headway_s=1),
    )
    row = table.query("scope_id == 'downstream:0:s1:1' and metric == 'waiting_s'").iloc[
        0
    ]
    assert np.isnan(row.value) and row.n == 0


def test_trip_duration_uses_first_departure_last_arrival():
    from krakbus.scenarios.operational_metrics import score_operational

    net, result, events, regions = fixture()
    events.loc[events.stop_sequence.eq(1), "dep_ts"] += 20
    table = score_operational(
        events,
        variant_plan(net),
        regions,
        result.decisions,
        MetricSettings(min_n=2, min_headway_s=1),
    )
    assert table.query("metric == 'trip_duration_median_s'").iloc[0].value == 100.0
    assert table.query("metric == 'hold_total_s'").iloc[0].value == 0.0
    assert table.query("metric == 'hold_trip_p90_s'").iloc[0].value == 0.0


def test_pair_ci_does_not_pool_models(workspace):
    from krakbus.scenarios.uncertainty import summarize_effects
    from tests.scenarios.test_inputs import protocol
    from tests.scenarios.test_uncertainty import metric_rows

    p = replace(protocol(workspace), replications=3)
    data = metric_rows().assign(scope_id="one")
    other = metric_rows().assign(scope_id="two")
    other.loc[other.variant.eq("half"), "value"] += 5
    summary = summarize_effects(pd.concat([data, other]), p)
    assert summary.query("variant == 'half' and scope_id == 'one'").iloc[0].effect == 5
    assert summary.query("variant == 'half' and scope_id == 'two'").iloc[0].effect == 10
