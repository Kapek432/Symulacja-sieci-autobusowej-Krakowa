"""Porównuje dwa zestawy parametrów dla tego samego modelu chronologicznego."""

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import simulate

out = Path(sys.argv[1]).resolve() / "chronological-retro-v1"
root = out.parent
out.mkdir(parents=True, exist_ok=True)
registry_path = root / "scaleout-remaining-v1/registry"
verify_snapshot(registry_path)
registry = ModelRegistry.load(registry_path)
report = root / "chronological-pilot-v1/batch/report"
fits = verify_snapshot(report)["metadata"]["results"]
routes = ["195", "301", "610"]
assert {row["route_id"] for row in fits if row["status"] == "ok"} == set(routes)
assert all(row["n_trials"] == 64 for row in fits)
pilot_models = {}
for route in routes:
    fit = load_sim_config(report / f"route-{route}/best.yaml")
    assert fit.model.min_travel_s == 1.0
    pilot_models[route] = fit.model.routes[route]
plan = json.loads((out / "protocol.json").read_text())
assert routes == plan["routes"]
assert sha256(registry_path / "snapshot.json") == plan["registry_sha256"]
assert sha256(report / "snapshot.json") == plan["fit_report_sha256"]
options = load_config()
static = options.data.raw_dir / "static"
assert {p.name: sha256(p) for p in sorted(static.glob("GTFS_KRK_A_*.zip"))} == plan[
    "static_feeds"
]
index = index_schedule(load_schedule(static))
keys = ["trip_id", "stop_sequence", "stop_id"]
scores = []
slices = []
for day, inputs in plan["held_out"].items():
    obs_path = root / "events" / f"{day}.parquet"
    assert sha256(obs_path) == inputs["events_sha256"]
    net = build_network(index, day, options.data.timezone)
    active = sorted(net.trips.route_id.unique())
    base, _ = registry.resolve(active)
    chronological = replace(base.model, min_travel_s=1.0)
    fitted = replace(chronological, routes=chronological.routes | pilot_models)
    observations = pd.read_parquet(obs_path)
    observed = observations.loc[
        observations.arr_ok
        & np.isfinite(observations.arr_delay_s)
        & observations.route_id.isin(routes),
        keys + ["arr_delay_s", "arr_s", "route_id"],
    ].rename(columns={"arr_delay_s": "obs_s"})
    schedule = net.stop_times.assign(
        prev_stop_id=net.stop_times.groupby("trip_id").stop_id.shift()
    )
    observed = observed.merge(
        schedule[keys + ["arr_s", "prev_stop_id"]],
        on=keys,
        how="left",
        validate="many_to_one",
        suffixes=("", "_plan"),
    )
    assert observed.arr_s.eq(observed.arr_s_plan).all()
    observed["period"] = pd.cut(
        observed.arr_s.div(3600).mod(24),
        plan["period_bins_hour"],
        right=False,
        labels=["00-06", "06-10", "10-15", "15-19", "19-24"],
    )
    for seed in plan["seeds"]:
        for variant, model in [("inherited", chronological), ("refit", fitted)]:
            ev, meta = simulate(
                net, replace(base, model=model), None, variant, seed, "simpy", None
            )
            assert meta["n_boundary"] == 0 and len(ev) == len(net.stop_times)
            ev = ev[ev.route_id.isin(routes)]
            previous_departure = ev.groupby("trip_id").dep_ts.shift()
            assert not ev.arr_ts.lt(previous_departure).any()
            paired = observed.merge(
                ev[keys + ["arr_delay_s"]],
                on=keys,
                how="left",
                validate="many_to_one",
            )
            assert np.isfinite(paired.arr_delay_s).all()
            paired["abs_error_s"] = (paired.obs_s - paired.arr_delay_s).abs()
            for kind, group in [
                ("period", ["route_id", "period"]),
                ("incoming_stop_pair", ["route_id", "prev_stop_id", "stop_id"]),
            ]:
                aggregate = (
                    paired.groupby(group, observed=True)
                    .abs_error_s.agg(["size", "sum"])
                    .reset_index()
                )
                aggregate["slice"] = (
                    aggregate[group[1:]].astype(str).agg(" -> ".join, axis=1)
                )
                slices.append(
                    aggregate[["route_id", "slice", "size", "sum"]].assign(
                        kind=kind, variant=variant, seed=seed, day=day
                    )
                )
            for route, rows in paired.groupby("route_id"):
                obs_abs = rows.obs_s.abs()
                sim_abs = rows.arr_delay_s.abs()
                scores.append(
                    {
                        "day": day,
                        "seed": seed,
                        "variant": variant,
                        "route": route,
                        "n": len(rows),
                        "mae_s": (rows.obs_s - rows.arr_delay_s).abs().mean(),
                        "median_gap_s": abs(sim_abs.median() - obs_abs.median()),
                        "p90_gap_s": abs(sim_abs.quantile(0.9) - obs_abs.quantile(0.9)),
                    }
                )
    print(day, len(observed), flush=True)
frame = pd.DataFrame(scores)
paired = frame.pivot(
    index=["day", "seed", "route", "n"],
    columns="variant",
    values=["mae_s", "median_gap_s", "p90_gap_s"],
)
assert not paired.isna().any().any()
frame.to_csv(out / "scores.csv", index=False)
diagnostics = pd.concat(slices, ignore_index=True)
totals = diagnostics.groupby(
    ["route_id", "kind", "slice", "variant"], as_index=False
).agg(arrivals_times_seeds=("size", "sum"), error_sum=("sum", "sum"))
totals["mae_s"] = totals.error_sum / totals.arrivals_times_seeds
totals["arrivals"] = totals.arrivals_times_seeds // len(plan["seeds"])
diag = totals.pivot(
    index=["route_id", "kind", "slice", "arrivals"], columns="variant", values="mae_s"
).reset_index()
assert not diag[["inherited", "refit"]].isna().any().any()
diag = diag[diag.arrivals.ge(plan["min_arrivals_per_slice"])].copy()
diag["refit_minus_inherited_s"] = diag.refit - diag.inherited
diag.to_csv(out / "slice-diagnostics.csv", index=False)
grouped = frame.groupby(["route", "variant"])[
    ["mae_s", "median_gap_s", "p90_gap_s"]
].mean()
summary = {
    "days": sorted(plan["held_out"]),
    "seeds": plan["seeds"],
    "route_observations": frame.drop_duplicates(["day", "route"])
    .groupby("route")
    .n.sum()
    .to_dict(),
    "route_metrics": grouped.reset_index().to_dict("records"),
    "legacy_registry_sha256": sha256(registry_path / "snapshot.json"),
    "fit_report_sha256": sha256(report / "snapshot.json"),
}
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(grouped.round(1).to_string())
