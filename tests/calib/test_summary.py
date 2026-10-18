import numpy as np
import pandas as pd
import pytest

from krakbus.calib.summary import Settings, prepare_support, summarize


def sample():
    plan = pd.DataFrame(
        {
            "service_date": ["2026-10-05"] * 6,
            "trip_id": ["a"] * 3 + ["b"] * 3,
            "route_id": ["179"] * 6,
            "stop_sequence": [1, 3, 7] * 2,
            "stop_id": ["x", "y", "z"] * 2,
            "arr_s": [100, 200, 300, 600, 700, 800],
            "dep_s": [100, 200, 300, 600, 700, 800],
            "prev_trip": [None] * 3 + ["a"] * 3,
        }
    )
    ev = plan.copy()
    ev["vehicle_id"] = "v"
    ev["arr_delay_s"] = [10.0, 20.0, 40.0, 5.0, 15.0, 25.0]
    ev["dep_delay_s"] = ev.arr_delay_s
    ev["arr_ts"] = ev.arr_s + ev.arr_delay_s
    ev["dep_ts"] = ev.dep_s + ev.dep_delay_s
    ev["arr_good"] = True
    ev["dep_good"] = True
    chains = pd.DataFrame(
        {
            "service_date": ["2026-10-05"],
            "trip_id": ["a"],
            "next_trip_id": ["b"],
            "follows_block": [True],
        }
    )
    return ev, plan, chains


def test_known_statistics_and_identical_simulation():
    ev, plan, chains = sample()
    support = prepare_support(ev, plan, chains, Settings(min_n=1))
    obs = summarize(ev, support, source="obs")
    sim = ev.drop(columns=["arr_good", "dep_good"]).assign(vehicle_id="different")
    pd.testing.assert_frame_equal(obs, summarize(sim, support, source="sim"))
    assert obs.loc["segment/179/poza/q0.5", "value"] == 10
    assert obs.loc["loop/179/0/absorption", "value"] == 35
    assert obs.loc["loop/179/0/ontime", "value"] == 1
    assert np.isnan(obs.loc["chain/179/correlation", "value"])
    pd.testing.assert_frame_equal(
        obs, summarize(ev.sample(frac=1), support, source="obs")
    )


def test_no_bridge_and_fixed_support():
    ev, plan, chains = sample()
    ev.loc[(ev.trip_id == "a") & (ev.stop_sequence == 3), "arr_good"] = False
    support = prepare_support(ev, plan, chains, Settings(min_n=1))
    assert len(support.segments) == 3  # a: only y -> z, b: both
    sim = ev.drop(columns=["arr_good", "dep_good"]).drop(index=1)
    with pytest.raises(ValueError, match="wsparci"):
        summarize(sim, support, source="sim")


def test_episodes_independent_flags_and_ambiguity():
    ev, plan, chains = sample()
    later = ev.iloc[[0]].copy()
    later["arr_good"] = False
    later["dep_delay_s"] = 50
    later["dep_ts"] = 150
    ev = pd.concat([ev, later], ignore_index=True)
    support = prepare_support(ev, plan, chains, Settings())
    assert support.observed.iloc[0].arr_delay_s == 10
    assert support.observed.iloc[0].dep_delay_s == 50
    other = later.assign(vehicle_id="other")
    ambiguous = prepare_support(pd.concat([ev, other]), plan, chains, Settings())
    assert ambiguous.coverage["ambiguous_trips"] == 1
    assert set(ambiguous.segments.trip_id) == {"b"}


def test_boundary_conditioned_chain_excluded():
    ev, plan, chains = sample()
    plan.loc[plan.trip_id == "a", "route_id"] = "169"
    ev.loc[ev.trip_id == "a", "route_id"] = "169"
    support = prepare_support(ev, plan, chains, Settings(), routes=["179"])
    assert support.loops.empty


def test_common_u_and_zero_variance():
    rows = []
    for route in ["179", "169"]:
        for i, delta in enumerate([-3, 1, -1, 3]):
            trip = route + str(i)
            for seq in [1, 2]:
                rows.append(
                    {
                        "service_date": "2026-10-05",
                        "trip_id": trip,
                        "route_id": route,
                        "stop_sequence": seq,
                        "stop_id": str(seq),
                        "arr_s": i * 900 + seq * 50,
                        "dep_s": i * 900 + seq * 50,
                        "prev_trip": None,
                        "vehicle_id": trip,
                        "arr_good": True,
                        "dep_good": True,
                        "arr_ts": i * 900 + seq * 50,
                        "dep_ts": i * 900 + seq * 50,
                        "arr_delay_s": delta if seq == 2 else 0.0,
                        "dep_delay_s": 0.0,
                    }
                )
    ev = pd.DataFrame(rows)
    plan = ev[
        [
            "service_date",
            "trip_id",
            "route_id",
            "stop_sequence",
            "stop_id",
            "arr_s",
            "dep_s",
            "prev_trip",
        ]
    ]
    chains = pd.DataFrame(
        columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
    )
    support = prepare_support(ev, plan, chains, Settings(min_n=2, u_min_pairs=3))
    s = summarize(ev, support, source="obs")
    assert s.loc["u/169/179/correlation", "value"] == pytest.approx(1)
    flat = ev.assign(arr_delay_s=0.0, dep_delay_s=0.0)
    assert np.isnan(
        summarize(flat, support, source="sim").loc["u/169/179/correlation", "value"]
    )
    independent = ev.copy()
    independent.loc[(ev.route_id == "169") & (ev.stop_sequence == 2), "arr_delay_s"] = [
        1,
        3,
        -3,
        -1,
    ]
    assert summarize(independent, support, source="sim").loc[
        "u/169/179/correlation", "value"
    ] == pytest.approx(0)


def test_period_after_midnight_and_minimum_count():
    ev, plan, chains = sample()
    plan["dep_s"] = 31 * 3600
    settings = Settings(periods={"rano": (7, 9)}, min_n=100)
    support = prepare_support(ev, plan, chains, settings)
    s = summarize(ev, support, source="obs")
    assert s.loc["segment/179/rano/q0.5", "n"] == 4
    assert np.isnan(s.loc["segment/179/rano/q0.5", "value"])


def test_chain_known_correlation_and_observed_vehicle_mismatch():
    ev, plan, chains = sample()
    datasets = []
    for i, start in enumerate([5, 10, 15]):
        e = ev.assign(service_date=f"2026-10-{5 + i:02d}").copy()
        e.loc[e.trip_id.eq("a") & e.stop_sequence.eq(7), "arr_delay_s"] = start * 2
        e.loc[e.trip_id.eq("b") & e.stop_sequence.eq(1), "dep_delay_s"] = start
        datasets.append(e)
    events = pd.concat(datasets)
    plans = pd.concat(
        [plan.assign(service_date=d) for d in events.service_date.unique()]
    )
    pairs = pd.concat(
        [chains.assign(service_date=d) for d in events.service_date.unique()]
    )
    support = prepare_support(events, plans, pairs, Settings(min_n=2))
    s = summarize(events, support, source="obs")
    assert s.loc["chain/179/correlation", "value"] == pytest.approx(1)
    changed = events.copy()
    changed.loc[changed.trip_id.eq("b"), "vehicle_id"] = "different"
    assert prepare_support(changed, plans, pairs, Settings()).loops.empty


def test_snapshot_restores_support_and_network_without_current_inputs(tmp_path):
    from dataclasses import asdict

    from krakbus.calib.snapshot import create_snapshot, load_support

    ev, plan, chains = sample()
    support = prepare_support(ev, plan, chains, Settings(min_n=1))
    tables = {
        "observed.parquet": support.observed,
        "support/segments.parquet": support.segments,
        "support/loops.parquet": support.loops,
    }
    path = create_snapshot(
        tmp_path,
        "saved",
        {"settings": asdict(support.settings), "coverage": support.coverage},
        tables,
        {},
    )
    restored = load_support(path)
    pd.testing.assert_frame_equal(
        summarize(ev, support, source="obs"), summarize(ev, restored, source="obs")
    )


def test_u_cannot_drop_an_active_day():
    rows = []
    for day in ["2026-10-05", "2026-10-06"]:
        for route in ["179", "169"]:
            for i, delta in enumerate([-3, 1, -1, 3]):
                for seq in [1, 2]:
                    rows.append(
                        {
                            "service_date": day,
                            "trip_id": route + str(i),
                            "route_id": route,
                            "stop_sequence": seq,
                            "stop_id": str(seq),
                            "arr_s": i * 900 + seq * 50,
                            "dep_s": i * 900 + seq * 50,
                            "prev_trip": None,
                            "vehicle_id": route + str(i),
                            "arr_good": True,
                            "dep_good": True,
                            "arr_ts": i * 900 + seq * 50,
                            "dep_ts": i * 900 + seq * 50,
                            "arr_delay_s": delta if seq == 2 else 0.0,
                            "dep_delay_s": 0.0,
                        }
                    )
    ev = pd.DataFrame(rows)
    plan = ev[
        [
            "service_date",
            "trip_id",
            "route_id",
            "stop_sequence",
            "stop_id",
            "arr_s",
            "dep_s",
            "prev_trip",
        ]
    ]
    chains = pd.DataFrame(
        columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
    )
    support = prepare_support(ev, plan, chains, Settings(min_n=2, u_min_pairs=3))
    sim = ev.copy()
    sim.loc[sim.service_date.eq("2026-10-06"), "arr_delay_s"] = 0.0
    obs = summarize(ev, support, source="obs").loc["u/169/179/correlation"]
    simulated = summarize(sim, support, source="sim").loc["u/169/179/correlation"]
    assert obs["value"] == pytest.approx(1)
    assert np.isnan(simulated["value"])
    assert simulated["n"] == obs["n"] == 8
    assert simulated["n_days"] == obs["n_days"] == 2
