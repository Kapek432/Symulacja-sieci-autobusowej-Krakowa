"""Zapisuje lokalnego kandydata i pokrycie po pierwszej partii M6."""

import json
import sys
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.validation.scaleout import build_registry, coverage
from krakbus.validation.scaleout_run import training_frame

job = Path(sys.argv[1]).resolve() / "scaleout-batch-01"
plan = json.loads((job / "protocol.json").read_text())
training = Path(plan["training_snapshot"])
base = Path(plan["registry"])
report = job / "batch" / "report"
report_meta = verify_snapshot(report)["metadata"]
results = pd.DataFrame(report_meta["results"])
models = [
    report / f"route-{row.route_id}" / "route.yaml"
    for row in results.itertuples()
    if row.status == "ok"
]
old = verify_snapshot(base)
assert set(results.route_id) == set(plan["routes"])
assert not set(results.route_id).intersection(old["metadata"]["accepted_routes"])
assert sha256(training / "snapshot.json") == plan["training_snapshot_sha256"]
assert sha256(base / "snapshot.json") == plan["registry_sha256"]
assert sha256(report / "inputs/config.yaml") == plan["config_sha256"]
if not models:
    raise RuntimeError("Partia bez zaakceptowanych dopasowań.")
target = job / "registry"
if not target.exists():
    build_registry(base, models, target)
new = verify_snapshot(target)
new_routes = set(results.loc[results.status.eq("ok"), "route_id"])
assert set(new["metadata"]["accepted_routes"]) == (
    set(old["metadata"]["accepted_routes"]) | new_routes
)
assert all(new["files"][file] == digest for file, digest in old["files"].items())
frame = training_frame(training)
before = coverage(frame, base)
after = coverage(frame, target, results)
after.to_csv(job / "training-coverage.csv", index=False)
baseline = pd.read_csv(
    job.parent / "2026-11-06_city_simpy_s0" / "coverage.csv", dtype={"route_id": str}
)
active = baseline[["route_id", "sim_trips", "obs_trips", "paired_arrivals"]].merge(
    after, on="route_id", how="left", validate="one_to_one"
)
active["n_good"] = active.n_good.fillna(0).astype(int)
active["source"] = active.source.fillna("group:pooled")
active["status"] = active.status.fillna("not_in_snapshot")
active.loc[active.status.eq("group_only") & active.n_good.lt(200), "status"] = (
    "below_threshold"
)
active.loc[active.status.eq("group_only") & active.n_good.ge(200), "status"] = "pending"
active.to_csv(job / "active-coverage-2026-11-06.csv", index=False)
summary = {
    "batch": results[["route_id", "status", "n_good", "best_value"]].to_dict("records"),
    "training_arrival_share_before": before.loc[before.calibrated, "event_share"].sum(),
    "training_arrival_share_after": after.loc[after.calibrated, "event_share"].sum(),
    "active_routes": len(active),
    "active_statuses": active.status.value_counts().to_dict(),
    "registry_sha256": sha256(target / "snapshot.json"),
}
(job / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
print(json.dumps(summary, indent=2))
