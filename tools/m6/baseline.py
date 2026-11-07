"""Przebieg diagnostyczny #25 na najnowszym kompletnym dniu roboczym."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.observed.manifest import manifest_hash
from krakbus.sim.run import simulate
from krakbus.validation.profile import city_network

root = Path(sys.argv[1]).resolve()
registry_path = Path("data/processed/validation/m4-scaleout-v2/registries/batch-017")
days = pd.read_csv(root / "days.csv")
day = "2026-11-06"
day_record = days.set_index("service_date").loc[day]
assert day_record.status == "complete"
stamp = str(day_record.calendar_stamp)
static_file = next(Path("data/raw_A/static").glob(f"*_{stamp}.zip"))
net = city_network(day)
routes = sorted(net.trips.route_id.astype(str).unique())
registry = ModelRegistry.load(registry_path)
config, origins = registry.resolve(routes)
events, meta = simulate(net, config, None, "city", 0, "simpy", None)
assert set(events.trip_id) == set(net.trips.index)
assert set(events.route_id.astype(str)) == set(routes)
assert len(events) == len(net.stop_times)
assert np.isfinite(events.arr_delay_s).all()
assert meta["n_boundary"] == 0
key = ["trip_id", "stop_sequence", "stop_id"]
assert not events.duplicated(key).any()
assert net.trips.prev_trip.dropna().isin(net.trips.index).all()
obs = pd.read_parquet(root / "events" / f"{day}.parquet")
good = obs[obs.arr_ok & np.isfinite(obs.arr_delay_s)]
paired = good[key + ["arr_delay_s"]].merge(
    events[key + ["route_id", "arr_delay_s"]],
    on=key,
    how="inner",
    suffixes=("_obs", "_sim"),
    validate="many_to_one",
)
for kind in ("obs", "sim"):
    paired[f"abs_delay_{kind}_s"] = paired[f"arr_delay_s_{kind}"].abs()
coverage = pd.DataFrame({"route_id": routes, "source": [origins[r] for r in routes]})
for name, frame in [("sim", events), ("obs", obs)]:
    coverage = coverage.merge(
        frame.groupby("route_id").agg(
            **{
                f"{name}_trips": ("trip_id", "nunique"),
                f"{name}_events": ("trip_id", "size"),
            }
        ),
        on="route_id",
        how="left",
    )
coverage = coverage.merge(
    paired.groupby("route_id").agg(
        paired_arrivals=("trip_id", "size"),
        obs_median_abs_delay_s=("abs_delay_obs_s", "median"),
        sim_median_abs_delay_s=("abs_delay_sim_s", "median"),
    ),
    on="route_id",
    how="left",
)
for col in ("obs_trips", "obs_events", "paired_arrivals"):
    coverage[col] = coverage[col].fillna(0).astype(int)
training = pd.read_csv(
    registry_path.parent.parent / "coverage.csv", dtype={"route_id": str}
).rename(
    columns={"n_good": "frozen_training_arrivals", "status": "frozen_training_status"}
)
coverage = coverage.merge(
    training[["route_id", "frozen_training_arrivals", "frozen_training_status"]],
    on="route_id",
    how="left",
    validate="one_to_one",
)
coverage["frozen_training_arrivals"] = coverage.frozen_training_arrivals.fillna(
    0
).astype(int)
coverage["frozen_training_status"] = coverage.frozen_training_status.fillna(
    "not_listed"
)
prev_route = net.trips.prev_trip.map(net.trips.route_id)
meta.update(
    {
        "git_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip(),
        "observed_manifest_hash": manifest_hash(root / "manifest.json"),
        "calendar_stamp": stamp,
        "gtfs_file": static_file.name,
        "gtfs_sha256": sha256(static_file),
        "pipeline_config_sha256": sha256(Path("configs/config.yaml")),
        "registry": str(registry_path),
        "registry_hashes": {
            str(p.relative_to(registry_path)): sha256(p)
            for p in sorted(registry_path.rglob("*.yaml"))
        },
        "routes_sim": len(routes),
        "parameter_sources": coverage.source.value_counts().to_dict(),
        "cross_route_links": int(
            (prev_route.notna() & prev_route.ne(net.trips.route_id)).sum()
        ),
        "blocks_sim": events.vehicle_id.nunique(),
        "vehicles_obs": obs.vehicle_id.nunique(),
        "routes_obs": obs.route_id.nunique(),
        "routes_without_matched_arrivals": int(coverage.paired_arrivals.eq(0).sum()),
        "group_routes_with_at_least_200_frozen_arrivals": int(
            (
                coverage.source.ne("route") & coverage.frozen_training_arrivals.ge(200)
            ).sum()
        ),
        "trips_obs": obs.trip_id.nunique(),
        "events_obs": len(obs),
        "good_arrivals_obs": len(good),
        "paired_arrivals": len(paired),
        "obs_median_abs_delay_s": paired.abs_delay_obs_s.median(),
        "sim_median_abs_delay_s": paired.abs_delay_sim_s.median(),
    }
)
output = root / meta["run_id"]
output.mkdir()
events.to_parquet(output / "events.parquet", index=False)
coverage.to_csv(output / "coverage.csv", index=False)
(output / "run.json").write_text(json.dumps(meta, indent=2) + "\n")
print(
    json.dumps(
        {k: v for k, v in meta.items() if k not in {"model", "registry_hashes"}},
        indent=2,
    )
)
