"""Porównuje bazowy i rozszerzony rejestr na pięciu zamrożonych dniach."""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.observed.manifest import atomic_write_parquet
from krakbus.sim.network import build_network
from krakbus.sim.run import simulate
from krakbus.validation.shared import score_shared_segments

out = Path(sys.argv[1]).resolve() / "evaluation-v1"
root = out.parent
out.mkdir(parents=True, exist_ok=True)
phase = sys.argv[2]
assert phase in {"baseline", "expanded"}
first = json.loads((root / "scaleout-batch-01/protocol.json").read_text())
base = Path(first["registry"])
assert sha256(base / "snapshot.json") == first["registry_sha256"]
candidate = root / "scaleout-remaining-v1/registry"
registry_path = base if phase == "baseline" else candidate
verify_snapshot(registry_path)
registry = ModelRegistry.load(registry_path)
graph = Path("data/processed/validation/m4-city-reviewed-v1/partitions/block-graph")
verify_snapshot(graph)
pairs = pd.read_parquet(graph / "external-shared-pairs.parquet")
centres = pd.read_parquet(graph / "training-centres.parquet")
config_path = Path("configs/config.yaml")
assert sha256(config_path) == first["config_sha256"]
settings = yaml.safe_load(config_path.read_text())["validation"]
protocol = {
    "held_out": first["final_evaluation"],
    "baseline_sha256": first["registry_sha256"],
    "shared_graph_sha256": sha256(graph / "snapshot.json"),
    "seeds": settings["seeds"],
    "min_n": settings["min_n"],
    "window_s": settings["window_s"],
}
manifest = out / "protocol.json"
if manifest.exists():
    assert json.loads(manifest.read_text()) == protocol
else:
    manifest.write_text(json.dumps(protocol, indent=2) + "\n")
phase_meta = out / f"{phase}-registry.sha256"
digest = sha256(registry_path / "snapshot.json")
if phase_meta.exists():
    assert phase_meta.read_text().strip() == digest
else:
    phase_meta.write_text(digest + "\n")

cfg = load_config(config_path)
static = cfg.data.raw_dir / "static"
for day, inputs in protocol["held_out"].items():
    assert sha256(static / inputs["gtfs"]) == inputs["gtfs_sha256"]
    assert sha256(root / "events" / f"{day}.parquet") == inputs["events_sha256"]
index = index_schedule(load_schedule(static))
match_key = KEY + ["stop_id"]
window = SimpleNamespace(window_s=protocol["window_s"], min_n=protocol["min_n"])

for day in sorted(protocol["held_out"]):
    net = build_network(index, day, cfg.data.timezone)
    plan = plan_frame(net)
    grouped = plan.groupby("trip_id", sort=False)
    plan["next_sequence"] = grouped.stop_sequence.shift(-1)
    plan["to_stop"] = grouped.stop_id.shift(-1)
    routes = sorted(net.trips.route_id.astype(str).unique())
    model, _ = registry.resolve(routes)
    raw = pd.read_parquet(root / "events" / f"{day}.parquet")
    good = raw.loc[raw.arr_ok & np.isfinite(raw.arr_delay_s)]
    # W porównaniu rozkładów zachowujemy każdą poprawną obserwację przyjazdu.
    observed = good[match_key + ["arr_delay_s"]].rename(
        columns={"arr_delay_s": "observed_s"}
    )
    # Do korelacji przyrostów potrzebna jest jedna obserwacja na przystanek kursu.
    # Wybieramy medianę poprawnych czasów przyjazdu i odjazdu przy danym kluczu.
    segment_obs = raw.loc[
        raw.arr_ok | raw.dep_ok, KEY + ["arr_delay_s", "dep_delay_s"]
    ].copy()
    for kind in ("arr", "dep"):
        segment_obs[f"{kind}_delay_s"] = segment_obs[f"{kind}_delay_s"].where(
            raw[f"{kind}_ok"]
        )
    segment_obs = segment_obs.groupby(KEY, as_index=False)[
        ["arr_delay_s", "dep_delay_s"]
    ].median()
    present = set(routes)
    day_pairs = pairs[pairs.route_a.isin(present) & pairs.route_b.isin(present)]
    if phase == "baseline" and not (out / f"{day}-observed-shared.parquet").exists():
        shared = score_shared_segments(
            day_pairs, centres, plan, segment_obs, segment_obs, window
        )
        atomic_write_parquet(
            shared[shared.window.eq(-1)], out / f"{day}-observed-shared.parquet"
        )
    for seed in protocol["seeds"]:
        stem = out / f"{day}-{phase}-s{seed}"
        routes_path = stem.with_suffix(".parquet")
        shared_path = out / f"{stem.name}-shared.parquet"
        if routes_path.exists() and shared_path.exists():
            continue
        events, meta = simulate(net, model, None, "city", seed, "simpy", None)
        assert meta["n_boundary"] == 0 and len(events) == len(plan)
        joined = observed.merge(
            events[match_key + ["route_id", "arr_delay_s"]],
            on=match_key,
            how="left",
            validate="many_to_one",
        )
        assert np.isfinite(joined.arr_delay_s).all()
        joined["obs_abs_s"] = joined.observed_s.abs()
        joined["sim_abs_s"] = joined.arr_delay_s.abs()
        joined["abs_error_s"] = (joined.observed_s - joined.arr_delay_s).abs()

        def _metrics(rows):
            return {
                "n": len(rows),
                "obs_median_abs_s": rows.obs_abs_s.median(),
                "sim_median_abs_s": rows.sim_abs_s.median(),
                "obs_p90_abs_s": rows.obs_abs_s.quantile(0.9),
                "sim_p90_abs_s": rows.sim_abs_s.quantile(0.9),
                "paired_mae_s": rows.abs_error_s.mean(),
            }

        scores = [{"route_id": "__city__", **_metrics(joined)}]
        scores.extend(
            {"route_id": route, **_metrics(rows)}
            for route, rows in joined.groupby("route_id")
        )
        shared = score_shared_segments(
            day_pairs,
            centres,
            plan,
            events.assign(replication=seed),
            segment_obs,
            window,
        )
        atomic_write_parquet(shared[shared.window.eq(-1)], shared_path)
        atomic_write_parquet(pd.DataFrame(scores), routes_path)
    print(day, phase, f"{len(routes)} linii, {len(observed)} przyjazdów", flush=True)
