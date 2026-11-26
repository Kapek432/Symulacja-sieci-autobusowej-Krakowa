"""Ponawia dwie linie z poprawnym punktem startowym po nieokreślonej korelacji."""

import argparse
import json
import logging
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, replace
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.validation.scaleout import build_registry, coverage
from krakbus.validation.scaleout_run import training_frame

logger = logging.getLogger(__name__)
ROUTES = ["290", "608"]
SEEDS = [40301, 40302]


def candidate_registry(source, output):
    """Zapisuje jawne lokalne wartości początkowe przy tych samych warstwach wspólnych."""
    registry = ModelRegistry.load(source)
    verify_snapshot(source)
    with tempfile.TemporaryDirectory() as temporary:
        files = {
            name: source / name
            for name in ["global.yaml", "groups.yaml", "loo_freeze.yaml"]
        }
        for route in ROUTES:
            model, _ = registry.resolve([route])
            local = model.model.routes[route]
            changed = replace(
                local, loop=replace(local.loop, delta_mean_s=60.0, delta_sd_s=60.0)
            )
            path = Path(temporary) / f"{route}.yaml"
            path.write_text(
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "route_id": route,
                        "params": asdict(changed),
                        "provenance": {
                            "purpose": "initial_point_only",
                            "reason": "group_initial_point_has_undefined_chain_correlation",
                            "model_hashes": registry.hashes,
                        },
                    },
                    sort_keys=False,
                )
            )
            files[f"routes/{route}.yaml"] = path
        return create_snapshot(
            output.parent,
            output.name,
            {
                "routes": ROUTES,
                "model_hashes": registry.hashes,
                "delta_mean_s": 60.0,
                "delta_sd_s": 60.0,
                "selection_data": "CALIB_only",
            },
            {},
            files,
        )


def publish(root, reports, registry_path):
    """Zastępuje dwa nieudane dopasowania dopiero po obu pełnych restartach."""
    from run_final_locals import select

    base = root / "local-fits/registry"
    before = verify_snapshot(base)
    registry = ModelRegistry.load(base)
    artifacts = []
    selected = []
    for route in ROUTES:
        paths, rows = select(reports[route], [route], registry.hashes)
        if not paths or rows[0]["status"] != "ok":
            raise ValueError(f"nieukończone oba restarty linii {route}")
        artifacts.extend(paths)
        selected.extend(rows)
    new = build_registry(base, artifacts, registry_path)
    record = verify_snapshot(new)
    expected = set(before["metadata"]["accepted_routes"]) | set(ROUTES)
    if set(record["metadata"]["accepted_routes"]) != expected or len(expected) != 155:
        raise ValueError("niepełny końcowy zbiór modeli lokalnych")
    old = pd.read_csv(root / "local-fits/outcomes.csv", dtype={"route_id": str})
    old = old.loc[~old.route_id.isin(ROUTES)]
    outcomes = pd.concat([old, pd.DataFrame(selected)], ignore_index=True)
    audit = root / "local-retry-v1"
    outcomes.to_csv(audit / "outcomes.csv", index=False)
    cover = coverage(training_frame(root / "local-training"), new, outcomes)
    cover.to_csv(audit / "coverage.csv", index=False)
    create_snapshot(
        audit,
        "selection",
        {
            "selected": selected,
            "registry_sha256": sha256(new / "snapshot.json"),
            "accepted_routes": sorted(expected),
        },
        {},
        {
            f"{route}/seed-{seed}.json": report / "snapshot.json"
            for route, own in reports.items()
            for seed, report in own.items()
        },
    )
    progress = json.loads((root / "local-fits/progress.json").read_text())
    progress.update(
        status="complete",
        completed_routes=155,
        accepted_routes=155,
        failed_routes=[],
        registry=str(new.resolve()),
        retry_selection_sha256=sha256(audit / "selection/snapshot.json"),
    )
    (root / "local-fits/progress.json").write_text(
        json.dumps(progress, indent=2) + "\n"
    )
    return new


def run(root, source, config_dir):
    """Wykonuje maksymalnie dwa pełne restarty po 64 próby na każdą linię."""
    output = root / "local-retry-v1"
    training = root / "local-training"
    worker = (root / "worker").resolve()
    verify_snapshot(worker)
    verify_snapshot(training)
    frozen = verify_snapshot(source)["metadata"]
    if frozen["worker_sha256"] != sha256(worker / "snapshot.json"):
        raise ValueError("inny worker dopasowania")
    initial = candidate_registry(source, output / "initial-registry")
    configs = create_snapshot(
        output,
        "inputs",
        {
            "training_sha256": sha256(training / "snapshot.json"),
            "worker_sha256": sha256(worker / "snapshot.json"),
            "initial_registry_sha256": sha256(initial / "snapshot.json"),
            "trials": 64,
            "seeds": SEEDS,
        },
        {},
        {
            **{f"seed-{s}.yaml": config_dir / f"local-{s}.yaml" for s in SEEDS},
            "producer.py": Path(__file__).resolve(),
        },
    )

    def fit(route):
        reports = {}
        for seed in SEEDS:
            target = output / f"route-{route}/seed-{seed}"
            report = target / "report"
            config = configs / f"seed-{seed}.yaml"
            if not report.exists():
                command = [
                    sys.executable,
                    "-m",
                    "krakbus.calib.batch",
                    "--snapshot",
                    str(training),
                    "--registry",
                    str(initial),
                    "--routes",
                    route,
                    "--output",
                    str(target),
                    "--config",
                    str(config),
                    "--attempt",
                    "initial-point-retry-v1",
                ]
                if target.exists():
                    command.append("--resume")
                target.parent.mkdir(parents=True, exist_ok=True)
                logger.info("Start linii %s, seed %s", route, seed)
                with (target.parent / f"seed-{seed}.log").open("a") as log:
                    subprocess.run(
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
                        check=True,
                    )
            record = verify_snapshot(report)
            if record["files"]["inputs/config.yaml"] != sha256(config) or record[
                "files"
            ]["inputs/training-snapshot.json"] != sha256(training / "snapshot.json"):
                raise ValueError("zmienione wejścia raportu retry")
            reports[seed] = report
        return route, reports

    state = {
        "stage": "local_initial_point_retry",
        "status": "running",
        "routes": ROUTES,
        "trials_per_restart": 64,
        "seeds": SEEDS,
    }
    (output / "progress.json").write_text(json.dumps(state, indent=2) + "\n")
    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            reports = dict(pool.map(fit, ROUTES))
        models = publish(root, reports, output / "registry")
        state.update(status="complete", registry=str(models))
    except BaseException as exc:
        state.update(status="failed", error=str(exc))
        raise
    finally:
        (output / "progress.json").write_text(json.dumps(state, indent=2) + "\n")
    logger.info("Gotowy rejestr 155 linii: %s", models)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--source", type=Path, default=ROOT / "configs/final/v1/spatial"
    )
    parser.add_argument("--config-dir", type=Path, default=ROOT / "configs/final/v1")
    args = parser.parse_args()
    setup_logging()
    run(args.root.resolve(), args.source.resolve(), args.config_dir.resolve())
