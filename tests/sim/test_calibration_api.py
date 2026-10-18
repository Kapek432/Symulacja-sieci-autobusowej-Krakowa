from dataclasses import replace

import pandas as pd
import pytest

from krakbus.calib.context import CalibrationContext
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.route_api import CalibrationAPI
from krakbus.calib.summary import Settings, Support, prepare_support, summarize
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import simulate


def context(net):
    cfg = load_sim_config()
    observed, _ = simulate(net, cfg, ["A", "B"], "fixture", 0, "fast", None)
    observed = observed.assign(arr_good=True, dep_good=True)
    plan = net.stop_times.merge(
        net.trips[["route_id", "prev_trip"]], left_on="trip_id", right_index=True
    ).assign(service_date=net.service_date)
    chains = pd.DataFrame(
        columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
    )
    support = prepare_support(observed, plan, chains, Settings(min_n=1), ["A", "B"])
    ctx = CalibrationContext(
        support, {net.service_date: net}, {net.service_date: None}, cfg, ["A", "B"]
    )
    reference = summarize(observed, support, source="obs")
    features = reference.loc[reference.index.str.startswith("segment/")].assign(
        scale=1.0, weight=1.0
    )
    return ctx, observed, FrozenObjective(features)


def test_route_filter_precedes_summary_and_distance_support_checks(small_net):
    ctx, events, frozen = context(small_net)
    with CalibrationAPI(ctx, frozen=frozen) as api:
        only_a = events.loc[events.route_id.eq("A")]
        summary = api.summarize(only_a, route_id="A", source="obs")
        assert set(summary.index.str.split("/").str[1]) == {"A"}
        assert api.objective(route_id="A").distance(summary) == 0
        assert api.context_for("A").routes == ["A"]
        assert api.context_for("A").networks[small_net.service_date] is small_net
        with pytest.raises(ValueError):
            api.context_for("outside")
    with (
        CalibrationAPI(ctx, partition="valid") as api,
        pytest.raises(ValueError, match="valid"),
    ):
        api.objective(route_id="A", settings={})


def test_parallel_replications_match_cached_sequential_values(small_net, monkeypatch):
    ctx, _, frozen = context(small_net)
    expected = ctx.evaluate(ctx.sim_config, [101, 202, 303])
    with CalibrationAPI(ctx, frozen=frozen, workers=2) as api:
        first = api.evaluate(ctx.sim_config, [101, 202, 303])
        pd.testing.assert_frame_equal(first, expected, check_exact=True)
        second = api.evaluate(ctx.sim_config, [101, 202, 303])
        pd.testing.assert_frame_equal(second, expected, check_exact=True)
        with pytest.raises(ValueError):
            api.evaluate(ctx.sim_config, [101, 101])
    with CalibrationAPI(ctx, frozen=frozen, workers=1) as api:
        monkeypatch.setattr(
            pd,
            "read_parquet",
            lambda *a, **k: (_ for _ in ()).throw(AssertionError("I/O in trial")),
        )
        actual = api.evaluate(ctx.sim_config, [101, 202, 303])
        pd.testing.assert_frame_equal(actual, expected, check_exact=True)


def test_numeric_and_string_route_ids_share_the_same_frozen_objective(small_net):
    ctx, _, _ = context(small_net)
    mapping = {"A": "179", "B": "169"}
    net = replace(
        small_net,
        trips=small_net.trips.assign(route_id=small_net.trips.route_id.map(mapping)),
    )
    day2 = "2026-10-15"

    def duplicate(frame):
        frame = frame.copy()
        if "route_id" in frame:
            frame["route_id"] = frame.route_id.map(mapping)
        return pd.concat([frame, frame.assign(service_date=day2)], ignore_index=True)

    support = Support(
        duplicate(ctx.support.observed),
        duplicate(ctx.support.segments),
        duplicate(ctx.support.loops),
        ctx.support.settings,
        ctx.support.coverage,
    )
    ctx = replace(
        ctx,
        support=support,
        networks={
            net.service_date: net,
            day2: replace(net, service_date=day2, day_start=net.day_start + 86400),
        },
        end_delays={net.service_date: None, day2: None},
        routes=["179", "169"],
    )
    settings = {
        "bootstrap_replicates": 2,
        "bootstrap_seed": 1,
        "bootstrap_min_valid_fraction": 1.0,
        "scale_floors": {"s": 5.0, "fraction": 0.05, "correlation": 0.05},
        "family_weights": {"segment": 1.0, "loop": 1.0, "chain": 1.0, "u": 1.0},
    }
    with CalibrationAPI(ctx) as api:
        first = api.objective(route_id=179, settings=settings)
        assert not first.features.empty
        with pytest.raises(ValueError, match="zmienione"):
            api.objective(route_id="179", settings={**settings, "bootstrap_seed": 2})
