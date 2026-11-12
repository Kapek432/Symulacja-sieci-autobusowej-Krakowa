"""Ponownie dopasowuje wszystkie linie po zamrożeniu nowych warstw i prognoz LOO."""

import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.sim.params import load_sim_config
from krakbus.validation.artifacts import open_run
from krakbus.validation.queue import (
    available_cpus,
    available_memory_gib,
    resolve_route_jobs,
)
from krakbus.validation.scaleout import build_registry, coverage
from krakbus.validation.scaleout_run import (
    _retry,
    failed_routes,
    queue_batches,
    training_frame,
)

ROOT = Path(__file__).resolve().parents[2]
logger = logging.getLogger("scheduled_route_refit")


def verify_refit_layers(registry, protocol):
    """Odrzuca stare parametry i automatyczne przełączenie starego modelu na nową regułę."""
    raw = yaml.safe_load((registry / "global.yaml").read_text())
    model = raw["model"]
    if (
        model.get("not_before_schedule") is not True
        or model.get("min_travel_s") != 1.0
        or raw.get("calibration", {}).get("training_snapshot_sha256")
        != protocol["snapshot_sha256"]
    ):
        raise ValueError("Niezgodna reguła lub migawka nowych warstw")
    group = yaml.safe_load((registry / "groups.yaml").read_text()).get("provenance", {})
    if (
        group.get("training_snapshot_sha256") != protocol["snapshot_sha256"]
        or not group.get("source_global_model_sha256")
        or group["source_global_model_sha256"]
        != raw["calibration"].get("source_model_sha256")
    ):
        raise ValueError("Niezgodne pochodzenie nowych grup")


def initial_registry(root, registry, protocol):
    """Utrwala sześć wspólnie dopasowanych linii bez kopiowania starych fitów."""
    verify_refit_layers(registry, protocol)
    reg = ModelRegistry.load(registry)
    require_loo_freeze(reg, reg.excluded_routes)
    fit = root / "corridor"
    result = json.loads((fit / "result.json").read_text())
    if result["n_trials"] != protocol["corridor_trials"]:
        raise ValueError("Nieukończony fit korytarza")
    fitted = load_sim_config(fit / "best.yaml")
    routes = sorted(protocol["corridor_routes"])
    sources = {
        name: registry / name
        for name in ["global.yaml", "groups.yaml", "loo_freeze.yaml"]
    }
    origins = {}
    for route in routes:
        path = registry / "routes" / (route + ".yaml")
        raw = yaml.safe_load(path.read_text())
        resolved, where = reg.resolve([route])
        if (
            where[route] != "route"
            or resolved.model.routes[route] != fitted.model.routes[route]
            or raw["provenance"]["source_model_sha256"] != sha256(fit / "best.yaml")
        ):
            raise ValueError(
                "Warstwa linii nie pochodzi z nowego wspólnego dopasowania"
            )
        sources["routes/" + route + ".yaml"] = path
        origins[route] = {
            "attempt": "joint-corridor",
            "source_model_sha256": sha256(fit / "best.yaml"),
            "route_sha256": sha256(path),
        }
    return create_snapshot(
        root,
        "initial-registry",
        {
            "model_hashes": reg.hashes,
            "accepted_routes": routes,
            "route_origins": origins,
        },
        {},
        sources,
    )


def run(root, registry, jobs):
    """Uruchamia wszystkie pozostałe linie i publikuje tylko kolejne kompletne partie."""
    protocol = json.loads((root / "protocol.json").read_text())
    worker = Path(protocol["worker"])
    snapshot = Path(protocol["snapshot"])
    for key, path in [("worker", worker), ("snapshot", snapshot)]:
        verify_snapshot(path)
        if sha256(path / "snapshot.json") != protocol[key + "_sha256"]:
            raise ValueError("Zmieniona migawka " + key)
    base = initial_registry(root, registry, protocol)
    config = worker / "configs/config.yaml"
    raw = yaml.safe_load(config.read_text())
    processes, why = resolve_route_jobs(
        jobs,
        batch_workers=raw["calibration"]["batch"]["workers"],
        memory_per_job_gib=raw["calibration"]["queue"]["memory_per_job_gib"],
        memory_fraction=raw["calibration"]["queue"]["memory_fraction"],
        cpus=available_cpus(),
        memory_gib=available_memory_gib(),
    )
    logger.info("Równoległe partie: %s (%s)", processes, why)
    training = training_frame(snapshot)
    rank = (
        training.groupby("route_id")
        .arr_delay_s.count()
        .sort_values(ascending=False, kind="stable")
    )
    accepted = set(verify_snapshot(base)["metadata"]["accepted_routes"])
    protected = set(ModelRegistry.load(base).excluded_routes)
    remaining = [str(route) for route in rank.index if str(route) not in accepted]
    remaining.sort(
        key=lambda route: (route not in protected, -int(rank.loc[route]), route)
    )
    batches = [
        (i // 3 + 1, root / "routes" / f"batch-{i // 3 + 1:03d}", remaining[i : i + 3])
        for i in range(0, len(remaining), 3)
    ]
    output = root / "routes"
    identity = {
        "snapshot_sha256": protocol["snapshot_sha256"],
        "worker_sha256": protocol["worker_sha256"],
        "registry_sha256": sha256(base / "snapshot.json"),
        "config_sha256": sha256(config),
        "batches": {str(number): routes for number, _, routes in batches},
    }
    resume = (output / "execution/run.json").exists()
    open_run(output / "execution", identity, resume=resume)
    state = {"registry": base}

    def launch(folder, routes, resume_batch):
        logger.info("Start %s: %s", folder.name, routes)
        command = [
            sys.executable,
            "-m",
            "krakbus.calib.batch",
            "--snapshot",
            str(snapshot),
            "--registry",
            str(base),
            "--routes",
            *routes,
            "--output",
            str(folder),
            "--config",
            str(config),
        ]
        if resume_batch:
            command.append("--resume")
        with (output / (folder.name + ".log")).open("a") as log:
            return subprocess.Popen(
                command,
                cwd=worker,
                env={
                    **os.environ,
                    "PYTHONPATH": str(worker / "src"),
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1",
                },
                stdout=log,
                stderr=subprocess.STDOUT,
            )

    def publish(number, results, outcomes):
        report = output / f"batch-{number:03d}/report"
        target = output / "registries" / f"batch-{number:03d}"
        models = [
            report / f"route-{row['route_id']}/route.yaml"
            for row in results
            if row["status"] == "ok"
        ]
        if target.exists():
            verify_snapshot(target)
        else:
            build_registry(state["registry"], models, target)
        state["registry"] = target
        frame = pd.DataFrame(outcomes)
        cover = coverage(training, target, frame)
        atomic_write_bytes(output / "outcomes.csv", frame.to_csv(index=False).encode())
        atomic_write_bytes(output / "coverage.csv", cover.to_csv(index=False).encode())
        record = {
            "stage": "routes",
            "status": "running",
            "published_batch": number,
            "n_batches": len(batches),
            "accepted_routes": int(cover.calibrated.sum()),
            "coverage": float(cover.loc[cover.calibrated, "event_share"].sum()),
            "registry": str(target),
        }
        atomic_write_bytes(
            root / "progress.json", (json.dumps(record, indent=2) + "\n").encode()
        )
        logger.info(
            "Partia %s/%s: %s",
            number,
            len(batches),
            [(r["route_id"], r["status"]) for r in results],
        )
        return True

    initial = {
        "stage": "routes",
        "status": "running",
        "published_batch": 0,
        "n_batches": len(batches),
        "n_routes_to_fit": len(remaining),
        "accepted_routes": len(accepted),
        "registry": str(base),
    }
    atomic_write_bytes(
        root / "progress.json", (json.dumps(initial, indent=2) + "\n").encode()
    )
    rows = queue_batches(batches, processes, launch, publish, output / "failures.jsonl")
    outcomes = pd.DataFrame(rows)
    atomic_write_bytes(output / "outcomes.csv", outcomes.to_csv(index=False).encode())
    failed = outcomes.loc[outcomes.status.isin(["failed", "crashed"])]
    final_coverage = coverage(training, state["registry"], outcomes)
    atomic_write_bytes(
        output / "coverage.csv", final_coverage.to_csv(index=False).encode()
    )
    result = {
        "stage": "routes",
        "status": "needs_retry" if len(failed) else "complete",
        "registry": str(state["registry"]),
        "n_batches": len(batches),
        "accepted_routes": int(final_coverage.calibrated.sum()),
        "coverage": float(
            final_coverage.loc[final_coverage.calibrated, "event_share"].sum()
        ),
        "failed": failed.route_id.tolist(),
        "status_counts": outcomes.status.value_counts().to_dict(),
    }
    atomic_write_bytes(
        output / "result.json", (json.dumps(result, indent=2) + "\n").encode()
    )
    atomic_write_bytes(
        root / "progress.json", (json.dumps(result, indent=2) + "\n").encode()
    )


def retry_run(root, registry, jobs):
    """Ponawia nieudane linie istniejącym, wznawialnym pipeline'em warm-start."""
    output = root / "routes"
    result_file = output / "result.json"
    result = json.loads(result_file.read_text())
    if result.get("status_counts", {}).get("crashed", 0) and not result.get(
        "retry_attempt"
    ):
        raise ValueError(
            "Najpierw wznów niedokończone zwykłe partie bez --retry-failed"
        )
    protocol = json.loads((root / "protocol.json").read_text())
    worker, snapshot = Path(protocol["worker"]), Path(protocol["snapshot"])
    for key, path in [("worker", worker), ("snapshot", snapshot)]:
        verify_snapshot(path)
        if sha256(path / "snapshot.json") != protocol[key + "_sha256"]:
            raise ValueError("Zmieniona migawka " + key)
    published = Path(result["registry"])
    verify_snapshot(published)
    verify_refit_layers(published, protocol)
    reg = ModelRegistry.load(published)
    require_loo_freeze(reg, reg.excluded_routes)
    config = worker / "configs/config.yaml"
    raw = yaml.safe_load(config.read_text())
    training = training_frame(snapshot)
    processes, _ = resolve_route_jobs(
        jobs,
        batch_workers=raw["calibration"]["batch"]["workers"],
        memory_per_job_gib=raw["calibration"]["queue"]["memory_per_job_gib"],
        memory_fraction=raw["calibration"]["queue"]["memory_fraction"],
        cpus=available_cpus(),
        memory_gib=available_memory_gib(),
    )
    if result.get("status") not in (None, "complete", "needs_retry"):
        raise ValueError("Najpierw dokończ zwykłe partie")

    def start(folder, routes, resume_batch, extra):
        command = [
            sys.executable,
            "-m",
            "krakbus.calib.batch",
            "--snapshot",
            str(snapshot),
            "--registry",
            str(published),
            "--routes",
            *routes,
            "--output",
            str(folder),
            "--config",
            str(config),
            *extra,
        ]
        if resume_batch:
            command.append("--resume")
        with (folder.parent / (folder.name + ".log")).open("a") as log:
            return subprocess.Popen(
                command,
                cwd=worker,
                env={
                    **os.environ,
                    "PYTHONPATH": str(worker / "src"),
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1",
                },
                stdout=log,
                stderr=subprocess.STDOUT,
            )

    atomic_write_bytes(
        root / "progress.json",
        (
            json.dumps(
                {
                    "stage": "route_retry",
                    "status": "running",
                    "registry": str(published),
                },
                indent=2,
            )
            + "\n"
        ).encode(),
    )
    # Gotowy, testowany retry dobiera warm-start wyłącznie z nowych fitów calib.
    target = _retry(snapshot, output, raw, training, 1.0, processes, start)
    outcomes = pd.read_csv(output / "outcomes.csv", dtype={"route_id": str})
    result = json.loads(result_file.read_text())
    remaining = failed_routes(outcomes)
    interrupted = bool(result.get("blocked_batch") or result.get("retry_attempt"))
    result.update(
        stage="route_retry",
        status="needs_retry" if remaining or interrupted else "complete",
        failed=remaining,
        registry=str(target),
    )
    atomic_write_bytes(result_file, (json.dumps(result, indent=2) + "\n").encode())
    atomic_write_bytes(
        root / "progress.json", (json.dumps(result, indent=2) + "\n").encode()
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/scheduled-start-refit-v1"
    )
    parser.add_argument(
        "--registry", type=Path, default=ROOT / "configs/calib/scheduled-start-v2"
    )
    parser.add_argument("--jobs", type=int, default=3)
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()
    setup_logging()
    root = args.root.resolve()
    with exclusive_run(root / "route-controller"):
        try:
            if args.retry_failed:
                retry_run(root, args.registry.resolve(), args.jobs)
            else:
                if any((root / "routes").glob("retry-[0-9][0-9][0-9]")):
                    raise ValueError("Po rozpoczęciu retry użyj --retry-failed")
                run(root, args.registry.resolve(), args.jobs)
        except BaseException as exc:
            path = root / "progress.json"
            state = (
                json.loads(path.read_text()) if path.exists() else {"stage": "routes"}
            )
            state.update(status="failed", error=str(exc), error_type=type(exc).__name__)
            atomic_write_bytes(path, (json.dumps(state, indent=2) + "\n").encode())
            raise


if __name__ == "__main__":
    main()
