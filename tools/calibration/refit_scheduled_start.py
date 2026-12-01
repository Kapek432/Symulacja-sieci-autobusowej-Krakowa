"""Przygotowuje nową migawkę i uruchamia wspólny refit DES bez wczesnych startów."""

import argparse
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import asdict, replace
from pathlib import Path

import yaml

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.sim.params import load_sim_config
from krakbus.validation.scaleout_run import freeze_worker


def freeze_evaluation(output, protocol):
    """Przypina manifest przyszłej oceny i odmawia podmiany jego treści."""
    source = ROOT / "configs/experiments/city-20261107/city-evaluation.json"
    return create_snapshot(
        output,
        "evaluation-spec",
        {
            "training_snapshot_sha256": protocol["snapshot_sha256"],
            "worker_sha256": protocol["worker_sha256"],
            "model_variant": protocol["model_variant"],
        },
        {},
        {"city-evaluation.json": source},
        expected_sources={"city-evaluation.json": sha256(source)},
    )


def prepare(output):
    source = ROOT / "data/processed/validation/m4-scaleout-support-v1"
    registry = ROOT / "data/processed/m6-20261107-v1/scaleout-remaining-v1/registry"
    old = verify_snapshot(source)
    verify_snapshot(registry)
    training = old["metadata"]["split"]["calib"]
    evaluation = json.loads(
        (ROOT / "configs/experiments/city-20261107/city-evaluation.json").read_text()
    )
    if set(training) & set(evaluation["held_out"]):
        raise ValueError("Trening i ocena muszą być rozłączne")
    if (output / "protocol.json").exists():
        protocol = json.loads((output / "protocol.json").read_text())
        for key in ("snapshot", "worker"):
            verify_snapshot(Path(protocol[key]))
            if (
                sha256(Path(protocol[key]) / "snapshot.json")
                != protocol[key + "_sha256"]
            ):
                raise ValueError("Zmieniona migawka " + key)
        if protocol["source_sha256"] != sha256(source / "snapshot.json"):
            raise ValueError("Zmienione wejścia treningowe")
        if protocol["legacy_registry_sha256"] != sha256(registry / "snapshot.json"):
            raise ValueError("Zmieniony historyczny rejestr")
        freeze_evaluation(output, protocol)
        return protocol
    routes = yaml.safe_load((ROOT / "configs/config.yaml").read_text())["calibration"][
        "corridor"
    ]["routes"]
    cfg, _ = ModelRegistry.load(registry).resolve(routes)
    cfg = replace(
        cfg, model=replace(cfg.model, min_travel_s=1.0, not_before_schedule=True)
    )
    raw = asdict(cfg)
    raw["periods"] = raw["model"].pop("periods")
    metadata = {
        **old["metadata"],
        "parent_snapshot_sha256": sha256(source / "snapshot.json"),
        "model_revision": cfg.model.variant,
        "sim_config": raw,
    }
    with tempfile.TemporaryDirectory() as temporary:
        sim = Path(temporary) / "sim.yaml"
        sim.write_text(yaml.safe_dump(json.loads(json.dumps(raw)), sort_keys=False))
        sources = {name: source / name for name in old["files"]}
        sources["sim.yaml"] = sim
        snapshot = create_snapshot(output, "training", metadata, {}, sources)
    worker = freeze_worker(ROOT, output / "worker")
    protocol = {
        "schema_version": 1,
        "model_variant": cfg.model.variant,
        "source": str(source),
        "source_sha256": sha256(source / "snapshot.json"),
        "legacy_registry": str(registry),
        "legacy_registry_sha256": sha256(registry / "snapshot.json"),
        "snapshot": str(snapshot.resolve()),
        "snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "worker": str(worker.resolve()),
        "worker_sha256": sha256(worker / "snapshot.json"),
        "training_days": training,
        "evaluation_days": list(evaluation["held_out"]),
        "corridor_routes": routes,
        "corridor_trials": 128,
        "start_rule": "scheduled start on every trip; no new holding at interior stops",
        "status": "prepared",
    }
    output.mkdir(parents=True, exist_ok=True)
    freeze_evaluation(output, protocol)
    (output / "protocol.json").write_text(
        json.dumps(protocol, indent=2, ensure_ascii=False) + "\n"
    )
    return protocol


def run_layers(output, protocol):
    """Ponawia kontrolę interakcji i fit grup na nowym, ukończonym korytarzu."""
    worker = Path(protocol["worker"])
    config = str(worker / "configs/config.yaml")
    fit = output / "corridor"
    result = json.loads((fit / "result.json").read_text())
    if (
        result["n_trials"] != protocol["corridor_trials"]
        or not (fit / "layers/global.yaml").exists()
    ):
        raise ValueError("Najpierw dokończ wspólny fit korytarza")
    steps = [
        (
            "interactions",
            "krakbus.calib.interaction_study",
            ["--snapshot", protocol["snapshot"], "--fit", str(fit)],
        ),
        (
            "groups",
            "krakbus.calib.group_fit",
            [
                "--snapshot",
                protocol["snapshot"],
                "--fit",
                str(fit),
                "--interaction-report",
                str(output / "interactions/report"),
            ],
        ),
    ]
    for name, module, arguments in steps:
        target = output / name
        if (target / "report/snapshot.json").exists():
            verify_snapshot(target / "report")
            continue
        command = [
            sys.executable,
            "-c",
            "from " + module + " import main; main()",
            *arguments,
            "--output",
            str(target),
            "--config",
            config,
        ]
        if name == "interactions" and target.exists():
            command.append("--resume")
        progress = {
            "stage": name,
            "status": "running",
            "log": str(output / (name + ".log")),
        }
        (output / "progress.json").write_text(json.dumps(progress, indent=2) + "\n")
        try:
            with (output / (name + ".log")).open("a") as log:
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
            verify_snapshot(target / "report")
            progress["status"] = "complete"
        except BaseException as exc:
            progress.update(status="failed", error=str(exc))
            raise
        finally:
            (output / "progress.json").write_text(json.dumps(progress, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--out", type=Path, default=ROOT / "data/processed/scheduled-start-refit-v1"
    )
    parser.add_argument("--prepare-only", action="store_true")
    parser.add_argument("--phase", choices=("corridor", "layers"), default="corridor")
    args = parser.parse_args()
    output = args.out.resolve()
    protocol = prepare(output)
    if args.prepare_only:
        return
    if args.phase == "layers":
        run_layers(output, protocol)
        return
    worker = Path(protocol["worker"])
    fit = output / "corridor"
    command = [
        sys.executable,
        "-c",
        "from krakbus.calib.corridor import main; main()",
        "--snapshot",
        protocol["snapshot"],
        "--output",
        str(fit),
        "--config",
        str(worker / "configs/config.yaml"),
        "--trials",
        str(protocol["corridor_trials"]),
    ]
    if (fit / "prepared/snapshot.json").exists():
        command.append("--resume")
    progress = {
        "stage": "corridor",
        "status": "running",
        "trials": protocol["corridor_trials"],
        "log": str(output / "corridor.log"),
    }
    (output / "progress.json").write_text(json.dumps(progress, indent=2) + "\n")
    try:
        with (output / "corridor.log").open("a") as log:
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
        model = load_sim_config(fit / "best.yaml").model
        if not model.not_before_schedule or model.min_travel_s != 1.0:
            raise ValueError("Fit nie zachował nowej reguły")
        progress.update(
            status="complete", result=json.loads((fit / "result.json").read_text())
        )
    except BaseException as exc:
        progress.update(status="failed", error=str(exc))
        raise
    finally:
        (output / "progress.json").write_text(json.dumps(progress, indent=2) + "\n")


if __name__ == "__main__":
    main()
