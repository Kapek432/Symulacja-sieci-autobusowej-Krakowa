"""Zamraża końcowe warstwy wspólną i grupową przed prognozami przestrzennymi."""

import argparse
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd

from krakbus.calib.freeze import freeze_layers
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.logger import setup_logging

REPO = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def freeze(root, output):
    """Publikuje niezmienne modele po pełnych budżetach obu grup i kontroli SHA."""
    diagnostic = root / "corridor-stability"
    if diagnostic.exists():
        flags = verify_snapshot(diagnostic)["metadata"]["report"]["flags"]
        if any(
            flags.get(k, False)
            for k in [
                "late_progress",
                "additional_seed_ranking_change",
                "additional_seed_baseline_regression",
                "additional_seed_feature_loss",
            ]
        ):
            raise ValueError("diagnostyka wymaga rozstrzygnięcia przed zamrożeniem")
    selection = verify_snapshot(root / "corridor/selection")["metadata"]
    fit = root / "corridor" / f"seed-{selection['selected_seed']}"
    if sha256(fit / "best.yaml") != selection["model_sha256"]:
        raise ValueError("zmieniony wybrany model korytarza")
    training = root / "training"
    worker = (root / "worker").resolve()
    inputs = root / "layers-inputs"
    for snapshot in [training, worker, inputs]:
        verify_snapshot(snapshot)
    for name, source in {
        "training.json": training / "snapshot.json",
        "worker.json": worker / "snapshot.json",
        "model.yaml": fit / "best.yaml",
    }.items():
        if sha256(inputs / name) != sha256(source):
            raise ValueError("zmienione wejścia warstw: " + name)
    report = root / "groups/report"
    groups = verify_snapshot(report)
    config = inputs / "calibration.yaml"
    if groups["files"].get("source/config.yaml") != sha256(config):
        raise ValueError("inna konfiguracja grup")
    results = pd.read_parquet(report / "results.parquet")
    if (
        len(results) != 2
        or set(results.sampler_seed) != {40201, 40202}
        or not results.n_trials.eq(96).all()
    ):
        raise ValueError("nieukończony budżet grup")
    for seed in [40201, 40202]:
        trials = pd.read_parquet(report / f"seed-{seed}/trials.parquet")
        if len(trials) != 96 or not trials.state.isin(["COMPLETE", "FAIL"]).all():
            raise ValueError("nieukończony budżet grup w historii prób")
    metadata = {
        "selected_seed": selection["selected_seed"],
        "training_sha256": sha256(training / "snapshot.json"),
        "worker_sha256": sha256(worker / "snapshot.json"),
        "groups_sha256": sha256(report / "snapshot.json"),
        "spatial_predictions_frozen": False,
    }
    with tempfile.TemporaryDirectory() as temporary:
        staging = Path(temporary) / "models"
        freeze_layers(fit, report, staging, training, config)
        files = {str(p.relative_to(staging)): p for p in staging.rglob("*.yaml")}
        files.update(
            {
                "source/training.json": training / "snapshot.json",
                "source/groups.json": report / "snapshot.json",
                "source/corridor-selection.json": root
                / "corridor/selection/snapshot.json",
                "source/worker.json": worker / "snapshot.json",
                "source/freeze.py": Path(__file__).resolve(),
            }
        )
        target = create_snapshot(output.parent, output.name, metadata, {}, files)
    logger.info(
        "Warstwy zamrożone: %s; SHA %s", target, sha256(target / "snapshot.json")
    )
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO / "data/processed/final-v1")
    parser.add_argument(
        "--output", type=Path, default=REPO / "configs/final/v1/spatial"
    )
    parser.add_argument("--execute", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    setup_logging()
    root, output = args.root.resolve(), args.output.resolve()
    if args.execute:
        freeze(root, output)
        return
    worker = (root / "worker").resolve()
    verify_snapshot(worker)
    subprocess.run(
        [
            sys.executable,
            str(Path(__file__).resolve()),
            "--root",
            str(root),
            "--output",
            str(output),
            "--execute",
        ],
        cwd=worker,
        env={
            **os.environ,
            "PYTHONPATH": str(worker / "src"),
            "OPENBLAS_NUM_THREADS": "1",
            "OMP_NUM_THREADS": "1",
        },
        check=True,
    )


if __name__ == "__main__":
    main()
