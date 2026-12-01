"""Uruchamia wznawialne partie M6 dla aktywnych linii."""

import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.validation.scaleout import build_registry, coverage
from krakbus.validation.scaleout_run import freeze_worker, training_frame

root = Path.cwd()
out = Path(sys.argv[1]).resolve() / "scaleout-remaining-v1"
out.mkdir(parents=True, exist_ok=True)
first = out.parent / "scaleout-batch-01"
protocol = json.loads((first / "protocol.json").read_text())
snapshot = (root / protocol["training_snapshot"]).resolve()
assert sha256(snapshot / "snapshot.json") == protocol["training_snapshot_sha256"]
base = first / "registry"
old = verify_snapshot(base)
worker = freeze_worker(root, out / "worker")
config = worker / "configs/config.yaml"
assert sha256(config) == protocol["config_sha256"]
active = pd.read_csv(first / "active-coverage-2026-11-06.csv", dtype={"route_id": str})
rank = active[active.status.eq("pending")].sort_values(
    ["n_good", "route_id"], ascending=[False, True]
)
routes = rank.route_id.tolist()
assert len(routes) == 116
batches = [
    (f"batch-{i // 3 + 2:03d}", routes[i : i + 3]) for i in range(0, len(routes), 3)
]
identity = {
    "snapshot_sha256": protocol["training_snapshot_sha256"],
    "registry_sha256": sha256(base / "snapshot.json"),
    "worker_sha256": sha256(worker / "snapshot.json"),
    "batches": dict(batches),
}
plan = out / "plan.json"
if plan.exists():
    assert json.loads(plan.read_text()) == identity
else:
    plan.write_text(json.dumps(identity, indent=2) + "\n")


def _run_batch(item):
    name, route_ids = item
    folder = out / name
    report = folder / "report"
    if not report.exists():
        cmd = [
            sys.executable,
            "-m",
            "krakbus.calib.batch",
            "--snapshot",
            str(snapshot),
            "--registry",
            str(base),
            "--routes",
            *route_ids,
            "--output",
            str(folder),
            "--config",
            str(config),
        ]
        if folder.exists():
            cmd.append("--resume")
        with (out / f"{name}.log").open("a") as log:
            subprocess.run(
                cmd,
                cwd=worker,
                stdout=log,
                stderr=subprocess.STDOUT,
                env={
                    **os.environ,
                    "PYTHONPATH": str(worker / "src"),
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1",
                },
                check=True,
            )
    record = verify_snapshot(report)["metadata"]
    rows = record["results"]
    assert {row["route_id"] for row in rows} == set(route_ids)
    print(name, [(row["route_id"], row["status"]) for row in rows], flush=True)
    return rows, [
        report / f"route-{row['route_id']}" / "route.yaml"
        for row in rows
        if row["status"] == "ok"
    ]


with ThreadPoolExecutor(max_workers=int(os.environ.get("M6_JOBS", "3"))) as pool:
    finished = list(pool.map(_run_batch, batches))
results = pd.DataFrame([row for rows, _ in finished for row in rows])
models = [path for _, paths in finished for path in paths]
target = out / "registry"
if not target.exists():
    build_registry(base, models, target)
new = verify_snapshot(target)
ok = set(results.loc[results.status.eq("ok"), "route_id"])
assert (
    set(new["metadata"]["accepted_routes"])
    == set(old["metadata"]["accepted_routes"]) | ok
)
assert all(new["files"][name] == value for name, value in old["files"].items())
training = training_frame(snapshot)
summary = coverage(training, target, results)
results.to_csv(out / "fits.csv", index=False)
summary.to_csv(out / "training-coverage.csv", index=False)
active = active[["route_id", "sim_trips", "obs_trips", "paired_arrivals"]].merge(
    summary, on="route_id", how="left", validate="one_to_one"
)
active["n_good"] = active.n_good.fillna(0).astype(int)
active["status"] = active.status.fillna("not_in_snapshot")
active["source"] = active.source.fillna("group:pooled")
active.loc[active.status.eq("group_only") & active.n_good.lt(200), "status"] = (
    "below_threshold"
)
active.to_csv(out / "active-coverage.csv", index=False)
payload = {
    "active_status": active.status.value_counts().to_dict(),
    "training_arrival_coverage": summary.loc[summary.calibrated, "event_share"].sum(),
    "registry_sha256": sha256(target / "snapshot.json"),
}
(out / "summary.json").write_text(json.dumps(payload, indent=2) + "\n")
print(json.dumps(payload, indent=2))
