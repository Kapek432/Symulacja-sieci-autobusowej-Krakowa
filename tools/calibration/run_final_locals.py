"""Uruchamia dwa restarty lokalne każdej kwalifikującej się linii po zamrożeniu LOO."""

import argparse
import json
import logging
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability_metrics import incumbent_curve
from krakbus.logger import setup_logging
from krakbus.validation.scaleout import build_registry, coverage
from krakbus.validation.scaleout_run import training_frame

REPO = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def select(reports, routes, hashes):
    """Wybiera model wyłącznie z dwóch pełnych i porównywalnych restartów."""
    if set(reports) != {40301, 40302}:
        raise ValueError("wymagane dwa restarty lokalne")
    records = {s: verify_snapshot(p) for s, p in reports.items()}
    if any(r["metadata"]["model_hashes"] != hashes for r in records.values()):
        raise ValueError("inne warstwy restartów lokalnych")
    artifacts, rows = [], []
    for route in routes:
        candidates = []
        for seed, record in records.items():
            results = [
                r for r in record["metadata"]["results"] if str(r["route_id"]) == route
            ]
            if len(results) != 1:
                raise ValueError("brak jednoznacznego wyniku linii")
            result = results[0]
            if result["status"] != "ok":
                continue
            fit = reports[seed] / f"route-{route}"
            trials = pd.read_parquet(fit / "trials.parquet")
            curve = incumbent_curve(trials)
            if (
                result["n_trials"] != 64
                or len(curve) != 64
                or float(curve.iloc[-1].best) != result["best_value"]
            ):
                raise ValueError("nieukończony lub niezgodny budżet lokalny")
            raw = yaml.safe_load((fit / "route.yaml").read_text())
            if raw["provenance"]["best_value"] != result["best_value"]:
                raise ValueError("inny wynik modelu lokalnego")
            candidates.append((float(result["best_value"]), seed, fit))
        if len(candidates) != 2:
            rows.append(
                {
                    "route_id": route,
                    "status": "needs_retry",
                    "completed_restarts": len(candidates),
                }
            )
            continue
        first = pd.read_parquet(candidates[0][2] / "prepared/objective.parquet")
        second = pd.read_parquet(candidates[1][2] / "prepared/objective.parquet")
        if not first.equals(second):
            raise ValueError("różne funkcje celu restartów lokalnych")
        value, seed, fit = min(candidates)
        artifacts.append(fit / "route.yaml")
        rows.append(
            {
                "route_id": route,
                "status": "ok",
                "selected_seed": seed,
                "best_value": value,
                "trials_per_restart": 64,
            }
        )
    return artifacts, rows


def run(root, registry_path, config_dir, jobs, memory_gib):
    """Mierzy pierwszą linię, a następnie wykonuje całą skończoną kolejkę."""
    from prepare_final_local_training import prepare

    registry = ModelRegistry.load(registry_path)
    require_loo_freeze(registry, registry.excluded_routes)
    model_record = verify_snapshot(registry_path)
    worker = (root / "worker").resolve()
    verify_snapshot(worker)
    if model_record["metadata"]["worker_sha256"] != sha256(worker / "snapshot.json"):
        raise ValueError("inny kod modeli i fitów lokalnych")
    if model_record["metadata"]["training_sha256"] != sha256(
        root / "training/snapshot.json"
    ):
        raise ValueError("inny trening modeli przestrzennych i planu lokalnego")
    training = prepare(root)
    plan = verify_snapshot(root / "route-plan")
    if (
        plan["metadata"]["training_sha256"] != sha256(root / "training/snapshot.json")
        or plan["metadata"]["sampler_seeds"] != [40301, 40302]
        or plan["metadata"]["trials_per_restart"] != 64
    ):
        raise ValueError("inny zamrożony plan lokalny")
    table = pd.read_parquet(root / "route-plan/coverage.parquet")
    eligible = table.loc[table.status.eq("eligible")].copy()
    eligible["protected"] = eligible.route_id.isin(registry.excluded_routes)
    eligible = eligible.sort_values(
        ["protected", "n_good", "route_id"], ascending=[False, False, True]
    )
    routes = eligible.route_id.tolist()
    if "179" not in routes:
        raise ValueError("linia pomiaru 179 nie kwalifikuje się")
    configs = create_snapshot(
        root,
        "local-configs",
        {
            "model_hashes": registry.hashes,
            "training_sha256": sha256(training / "snapshot.json"),
            "worker_sha256": sha256(worker / "snapshot.json"),
        },
        {},
        {
            **{
                f"seed-{s}.yaml": config_dir / f"local-{s}.yaml" for s in [40301, 40302]
            },
            "route-plan.json": root / "route-plan/snapshot.json",
            "loo_freeze.yaml": registry_path / "loo_freeze.yaml",
        },
    )
    for seed in [40301, 40302]:
        batch = yaml.safe_load((configs / f"seed-{seed}.yaml").read_text())[
            "calibration"
        ]["batch"]
        if (
            batch["sampler_seed"] != seed
            or batch["default_trials"] != 64
            or batch["workers"] != 1
        ):
            raise ValueError("inna konfiguracja restartu lokalnego")
    output = root / "local-fits"
    output.mkdir(exist_ok=True)
    env = {
        **os.environ,
        "PYTHONPATH": str(worker / "src"),
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
    }

    def launch(name, selected):
        folder = output / name
        folder.mkdir(exist_ok=True)
        reports = {}
        for seed in [40301, 40302]:
            target = folder / f"seed-{seed}"
            report = target / "report"
            cfg = configs / f"seed-{seed}.yaml"
            if not report.exists():
                # resource nie wymaga sysctl blokowanego przez sandbox narzędzia time.
                instrumented = (
                    "import resource,sys,time; "
                    "from krakbus.calib.batch import main; "
                    "started=time.monotonic(); main(); "
                    "peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; "
                    "print('FINAL_LOCAL_RSS_BYTES='+str(peak if sys.platform=='darwin' else peak*1024)); "
                    "print('FINAL_LOCAL_SECONDS='+str(time.monotonic()-started))"
                )
                command = ["uv", "run", "--no-sync"]
                command.extend(
                    [
                        "python",
                        "-c",
                        instrumented,
                        "--snapshot",
                        str(training),
                        "--registry",
                        str(registry_path),
                        "--routes",
                        *selected,
                        "--output",
                        str(target),
                        "--config",
                        str(cfg),
                    ]
                )
                if target.exists():
                    command.append("--resume")
                with (folder / f"seed-{seed}.log").open("a") as log:
                    subprocess.run(
                        command,
                        cwd=worker,
                        env=env,
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        check=True,
                    )
            record = verify_snapshot(report)
            if (
                record["metadata"]["routes"] != selected
                or record["files"]["inputs/config.yaml"] != sha256(cfg)
                or record["files"]["inputs/training-snapshot.json"]
                != sha256(training / "snapshot.json")
            ):
                raise ValueError("inne wejścia gotowej partii")
            reports[seed] = report
        artifacts, rows = select(reports, selected, registry.hashes)
        create_snapshot(
            folder,
            "selection",
            {"results": rows, "model_hashes": registry.hashes},
            {},
            {f"seed-{s}.json": p / "snapshot.json" for s, p in reports.items()},
        )
        return artifacts, rows

    def progress(rows, status, **extra):
        (output / "progress.json").write_text(
            json.dumps(
                {
                    "stage": "local_routes",
                    "status": status,
                    "planned_routes": len(routes),
                    "completed_routes": len(rows),
                    "accepted_routes": sum(r["status"] == "ok" for r in rows),
                    **extra,
                },
                indent=2,
            )
            + "\n"
        )

    rows, artifacts = [], []
    progress(rows, "running", phase="smoke_179")
    chosen, result = launch("smoke-179", ["179"])
    artifacts.extend(chosen)
    rows.extend(result)
    measurement = output / "smoke-179/seed-40302.log"
    match = (
        re.findall(r"FINAL_LOCAL_RSS_BYTES=(\d+)", measurement.read_text())
        if measurement.exists()
        else []
    )
    measured = int(match[-1]) / 1024**3 if match else None
    capacity = (
        max(1, int(memory_gib * 0.5 / max(2.8, 1.5 * measured)))
        if measured and memory_gib
        else 1
    )
    workers = min(jobs, capacity)
    resource = {
        "workers": workers,
        "memory_gib": memory_gib,
        "smoke_peak_rss_gib": measured,
        "memory_fraction": 0.5,
        "headroom_multiplier": 1.5,
        "minimum_job_gib": 2.8,
    }
    (output / "resources.json").write_text(json.dumps(resource, indent=2) + "\n")
    remaining = [r for r in routes if r != "179"]
    tasks = [
        (f"batch-{i // 3 + 1:03d}", remaining[i : i + 3])
        for i in range(0, len(remaining), 3)
    ]
    progress(rows, "running", phase="all_routes", **resource)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        pending = {
            pool.submit(launch, name, selected): name for name, selected in tasks
        }
        for future in as_completed(pending):
            chosen, result = future.result()
            artifacts.extend(chosen)
            rows.extend(result)
            progress(rows, "running", last_batch=pending[future], **resource)
            logger.info(
                "Ukończone linie: %d/%d; partia %s",
                len(rows),
                len(routes),
                pending[future],
            )
    models = build_registry(registry_path, artifacts, output / "registry")
    outcomes = pd.DataFrame(rows)
    outcomes.to_csv(output / "outcomes.csv", index=False)
    cover = coverage(training_frame(training), models, outcomes)
    cover.to_csv(output / "coverage.csv", index=False)
    failed = outcomes.loc[outcomes.status.ne("ok"), "route_id"].tolist()
    progress(
        rows,
        "needs_retry" if failed else "complete",
        failed_routes=failed,
        registry=str(models),
        **resource,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO / "data/processed/final-v1")
    parser.add_argument(
        "--registry", type=Path, default=REPO / "configs/final/v1/spatial"
    )
    parser.add_argument("--config-dir", type=Path, default=REPO / "configs/final/v1")
    parser.add_argument("--jobs", type=int, choices=[1, 2], default=2)
    parser.add_argument("--memory-gib", type=float)
    args = parser.parse_args()
    setup_logging()
    try:
        run(
            args.root.resolve(),
            args.registry.resolve(),
            args.config_dir.resolve(),
            args.jobs,
            args.memory_gib,
        )
    except BaseException as exc:
        output = args.root / "local-fits"
        output.mkdir(parents=True, exist_ok=True)
        (output / "failure.json").write_text(
            json.dumps({"status": "failed", "error": str(exc)}, indent=2) + "\n"
        )
        raise


if __name__ == "__main__":
    main()
