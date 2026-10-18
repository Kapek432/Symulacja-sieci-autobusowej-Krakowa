from dataclasses import asdict

import pandas as pd

from krakbus.calib.check import check_snapshot
from krakbus.calib.snapshot import create_snapshot
from krakbus.calib.summary import Settings, prepare_support
from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config
from krakbus.sim.run import simulate


def test_simulation_check_runs_from_snapshot(small_net, tmp_path):
    net = small_net
    ev, _ = simulate(net, load_sim_config(), ["A", "B"], "test", 0, "fast", None)
    ev = ev.assign(arr_good=True, dep_good=True)
    plan = net.stop_times.merge(
        net.trips[["route_id", "prev_trip"]], left_on="trip_id", right_index=True
    ).assign(service_date=net.service_date)
    chains = pd.DataFrame(
        columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
    )
    support = prepare_support(ev, plan, chains, Settings(min_n=1), ["A", "B"])
    tables = {
        "observed.parquet": support.observed,
        "support/segments.parquet": support.segments,
        "support/loops.parquet": support.loops,
        "boundary.parquet": support.observed.sort_values("stop_sequence")
        .groupby(["service_date", "trip_id"])
        .tail(1),
        f"network/{net.service_date}/trips.parquet": net.trips.reset_index(),
        f"network/{net.service_date}/stop_times.parquet": net.stop_times,
        f"network/{net.service_date}/segments.parquet": net.segments.reset_index(),
    }
    meta = {
        "settings": asdict(support.settings),
        "coverage": support.coverage,
        "networks": {net.service_date: {"day_start": net.day_start}},
        "routes": ["A", "B"],
        "split": {"calib": [net.service_date]},
    }
    path = create_snapshot(
        tmp_path, "prepared", meta, tables, {"sim.yaml": DEFAULT_SIM_CONFIG}
    )
    result, report = check_snapshot(path, ["A"], 0)
    assert report["days"] == 1
    assert report["segments"] > 0
    assert set(result.index.str.split("/").str[1]) == {"A"}


def test_cached_context_uses_fixed_seeds_and_does_not_reload_data(
    small_net, tmp_path, monkeypatch
):
    from dataclasses import replace

    from krakbus.calib.context import CalibrationContext
    from krakbus.sim.params import EtaParams

    net = small_net
    cfg = load_sim_config()
    ev, _ = simulate(net, cfg, ["A"], "test", 0, "fast", None)
    ev = ev.assign(arr_good=True, dep_good=True)
    plan = net.stop_times.merge(
        net.trips[["route_id", "prev_trip"]], left_on="trip_id", right_index=True
    ).assign(service_date=net.service_date)
    chains = pd.DataFrame(
        columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
    )
    support = prepare_support(ev, plan, chains, Settings(min_n=1), ["A"])
    ctx = CalibrationContext(
        support, {net.service_date: net}, {net.service_date: None}, cfg, ["A"]
    )
    monkeypatch.setattr(
        pd,
        "read_parquet",
        lambda *a, **k: (_ for _ in ()).throw(AssertionError("I/O in trial")),
    )
    a = ctx.evaluate(cfg, [1, 2])
    pd.testing.assert_frame_equal(a, ctx.evaluate(cfg, [1, 2]))
    changed = replace(cfg, model=replace(cfg.model, eta=EtaParams(df=3, scale_s=0)))
    assert not a.value.equals(ctx.evaluate(changed, [1, 2]).value)
    assert ctx.day_seed(1, "2026-10-05") != ctx.day_seed(1, "2026-10-06")
