"""Buduje replay całej sieci dla doby diagnostycznej z rejestrem M6."""

import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import load_config
from krakbus.observed.manifest import atomic_write_parquet
from krakbus.sim.run import simulate
from krakbus.validation.profile import city_network
from krakbus.viz.des_replay import build_positions, write_replay
from krakbus.viz.export_network import build_network, read_gtfs, write_network
from krakbus.viz.export_unity import export_meta, export_rows, stop_coords, write_export
from krakbus.viz.polyline import simplify

out = Path(sys.argv[1]).resolve() / "replay-v1"
root = out.parent
out.mkdir(parents=True, exist_ok=True)
day = "2026-11-06"
initial = root / f"{day}_city_simpy_s0/run.json"
baseline = json.loads(initial.read_text())
registry = root / "scaleout-remaining-v1/registry"
verify_snapshot(registry)
cfg = load_config()
gtfs = cfg.data.raw_dir / "static" / baseline["gtfs_file"]
assert sha256(gtfs) == baseline["gtfs_sha256"]
net = city_network(day)
routes = sorted(net.trips.route_id.astype(str).unique())
model, origins = ModelRegistry.load(registry).resolve(routes)
events, meta = simulate(net, model, None, "city_m6", baseline["seed"], "simpy", None)
assert len(events) == baseline["n_events"] and len(routes) == baseline["routes_sim"]
atomic_write_parquet(events, out / "events.parquet")
tables = read_gtfs(gtfs)
network = build_network(tables, routes, gtfs.name)
# Uproszczenie jest częścią geometrii replayu, nie wyniku DES.
for segment in network["segments"]:
    points = np.asarray(segment["points"], dtype=float).reshape(-1, 2)
    segment["points"] = simplify(points, 10.0).ravel().tolist()
network["meta"]["preview_geometry_tolerance_m"] = 10.0
network_path = write_network(network, out)
meta |= {
    "gtfs_versions": [gtfs.name],
    "gtfs_sha256": baseline["gtfs_sha256"],
    "registry_sha256": sha256(registry / "snapshot.json"),
    "observed_manifest_hash": baseline["observed_manifest_hash"],
    "n_route_models": sum(v == "route" for v in origins.values()),
}
run_path = out / "run.json"
run_path.write_text(json.dumps(meta, indent=2) + "\n")
event_points = export_rows(
    events, stop_coords(tables["stops"]), "sim", meta["run_id"], meta["seed"]
)
assert len(event_points) == 2 * len(events) and set(event_points.route_id) == set(
    routes
)
point_meta = export_meta(event_points, "sim", meta["run_id"], meta["seed"], day, routes)
point_meta |= {
    "gtfs": gtfs.name,
    "gtfs_sha256": baseline["gtfs_sha256"],
    "registry_sha256": meta["registry_sha256"],
    "note": "Zdarzenia DES w punktach przystanków; warstwa bez interpolacji.",
}
point_path = write_export(
    event_points, point_meta, out, "city-m6-stop-events", "parquet"
)
preview_model = replace(model, model=replace(model.model, min_travel_s=1.0))
preview_events, preview_meta = simulate(
    net, preview_model, None, "city_m6_preview", baseline["seed"], "simpy", None
)
preview_meta |= {
    "gtfs_versions": meta["gtfs_versions"],
    "registry_sha256": meta["registry_sha256"],
    "parameter_fit_variant": meta["model_variant"],
    "purpose": "Animacja z technicznym minimum przejazdu odcinka 1 s.",
}
atomic_write_parquet(preview_events, out / "preview-events.parquet")
preview_path = out / "preview-run.json"
preview_path.write_text(json.dumps(preview_meta, indent=2) + "\n")
rows, replay = build_positions(
    preview_events, network, preview_meta, 90, cfg.data.timezone, 100
)
replay |= {
    "network_sha256": sha256(network_path),
    "events_sha256": sha256(out / "preview-events.parquet"),
    "run_sha256": sha256(preview_path),
    "parameter_fit_variant": meta["model_variant"],
    "preview_geometry_tolerance_m": 10.0,
    "registry_sha256": meta["registry_sha256"],
    "visible_routes": int(rows.loc[rows.visible, "route_id"].nunique()),
    "routes_without_visible_samples": sorted(
        set(routes) - set(rows.loc[rows.visible, "route_id"])
    ),
    "stop_events_file": point_path.name,
    "stop_events_sha256": sha256(point_path),
}
assert (
    replay["accepted_trips"] + replay["diagnostics"]["invalid_trips"] == meta["n_trips"]
)
path = write_replay(rows, replay, out, "city-m6-replay")
header = json.loads(path.with_suffix(".meta.json").read_text())
assert sha256(path) == header["sha256"]
summary = {k: v for k, v in replay.items() if k not in {"routes", "diagnostics"}}
summary["diagnostics"] = {
    k: v for k, v in replay["diagnostics"].items() if k != "invalid_trip_ids"
}
(out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
