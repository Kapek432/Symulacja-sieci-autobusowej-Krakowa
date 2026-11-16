"""Rozszerza dwa ukończone fity do 256 prób po treningowym sygnale późnej poprawy."""

import argparse
import json
import logging
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

from krakbus.calib.snapshot import create_snapshot, verify_snapshot
from krakbus.logger import setup_logging

REPO = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def prepare(root):
    """Kopiuje stan zakończonych badań, zachowując oryginalne 128 prób."""
    diagnostic = root / "corridor-stability"
    report = verify_snapshot(diagnostic)["metadata"]["report"]
    if not report["flags"]["late_progress"]:
        raise ValueError("brak treningowego sygnału późnej poprawy")
    target = root / "refinement-256"
    sources = {"diagnostic.json": diagnostic / "snapshot.json"}
    for seed in [40101, 40102]:
        fit = root / "corridor" / f"seed-{seed}"
        result = json.loads((fit / "result.json").read_text())
        if result["n_trials"] != 128:
            raise ValueError("wymagane zakończone pierwotne 128 prób")
        verify_snapshot(fit / "prepared")
        for name in ["result.json", "study.sqlite3", "prepared/snapshot.json"]:
            sources[f"seed-{seed}/{name}"] = fit / name
    create_snapshot(
        target,
        "decision",
        {
            "reason": "late_CALIB_improvement_above_2_percent",
            "trials_per_restart": 256,
            "maximum_additional_trials_per_restart": 128,
            "sampler_seeds": [40101, 40102],
            "same_training_objective_and_parameter_bounds": True,
            "test_scores_used": False,
        },
        {},
        sources,
    )
    for name in ["training", "worker", "cohort-inputs", "raw-inputs", "observations"]:
        link = target / name
        if link.is_symlink():
            if link.resolve() != (root / name).resolve():
                raise ValueError("niezgodne wejścia rozszerzenia")
        elif link.exists():
            raise ValueError("zajęta ścieżka wejść rozszerzenia")
        else:
            link.symlink_to((root / name).resolve(), target_is_directory=True)
    for seed in [40101, 40102]:
        destination = target / "corridor" / f"seed-{seed}"
        if destination.exists():
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        # Publikujemy dopiero kompletną kopię. Dalsze próby zmieniają tylko tę kopię.
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
            staging = Path(temporary) / "fit"
            shutil.copytree(root / "corridor" / f"seed-{seed}", staging)
            staging.rename(destination)
    return target


def execute(root, config_dir, *, phase):
    """Wznawia ograniczone rozszerzenie, diagnostykę oraz zależne warstwy."""
    # Import z katalogu narzędzi pozwala użyć identycznych bramek obu etapów.
    from run_final_freeze import run_layers, select_corridor, verify_training_inputs

    verify_training_inputs(root, config_dir)
    target = prepare(root)
    worker = (root / "worker").resolve()
    verify_snapshot(worker)
    env = {
        **os.environ,
        "PYTHONPATH": str(worker / "src"),
        "OPENBLAS_NUM_THREADS": "1",
        "OMP_NUM_THREADS": "1",
    }

    def launch(module, arguments, log):
        with log.open("a") as output:
            subprocess.run(
                [
                    sys.executable,
                    "-c",
                    f"from {module} import main; main()",
                    *arguments,
                ],
                cwd=worker,
                env=env,
                stdout=output,
                stderr=subprocess.STDOUT,
                check=True,
            )

    config_sources = {
        f"seed-{seed}.yaml": worker
        / f"configs/final/v1/calibration-corridor-{seed}.yaml"
        for seed in [40101, 40102]
    }
    configs = create_snapshot(target, "configs", {}, {}, config_sources)
    state = {
        "stage": "corridor_refinement",
        "status": "running",
        "trials_per_restart": 256,
    }
    try:
        if phase in ["fits", "all"]:
            for seed in [40101, 40102]:
                state["seed"] = seed
                (target / "progress.json").write_text(
                    json.dumps(state, indent=2) + "\n"
                )
                fit = target / "corridor" / f"seed-{seed}"
                if json.loads((fit / "result.json").read_text())["n_trials"] == 256:
                    continue
                launch(
                    "krakbus.calib.corridor",
                    [
                        "--snapshot",
                        str(root / "training"),
                        "--output",
                        str(fit),
                        "--config",
                        str(configs / f"seed-{seed}.yaml"),
                        "--trials",
                        "256",
                        "--resume",
                    ],
                    target / "corridor" / f"seed-{seed}.log",
                )
            select_corridor(target / "corridor", [40101, 40102], 256)
        if phase in ["layers", "all"]:
            options = yaml.safe_load((config_dir / "stability.yaml").read_text())
            options["calibration"]["stability"]["trial_budgets"] = [128, 256]
            path = target / "stability.yaml"
            content = yaml.safe_dump(options, sort_keys=False)
            if path.exists() and path.read_text() != content:
                raise ValueError("zmieniona konfiguracja diagnostyki rozszerzenia")
            path.write_text(content)
            diagnostic = target / "corridor-stability"
            if not diagnostic.exists():
                launch(
                    "krakbus.calib.stability",
                    [
                        "--snapshot",
                        str(root / "training"),
                        "--runs",
                        *[
                            str(target / "corridor" / f"seed-{s}")
                            for s in [40101, 40102]
                        ],
                        "--output",
                        str(diagnostic),
                        "--config",
                        str(path),
                    ],
                    target / "stability.log",
                )
            flags = verify_snapshot(diagnostic)["metadata"]["report"]["flags"]
            if any(
                flags[k]
                for k in [
                    "late_progress",
                    "additional_seed_ranking_change",
                    "additional_seed_baseline_regression",
                    "additional_seed_feature_loss",
                ]
            ):
                state.update(status="needs_review", diagnostic_flags=flags)
                return
            # Rozrzut parametrów raportujemy osobno; nie jest CI ani dowodem złej prognozy.
            run_layers(target, config_dir, corridor_trials=256)
        state["status"] = "complete"
    except BaseException as exc:
        state.update(status="failed", error=str(exc))
        raise
    finally:
        (target / "progress.json").write_text(json.dumps(state, indent=2) + "\n")
    logger.info("Etap rozszerzenia ukończony: %s", phase)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO / "data/processed/final-v1")
    parser.add_argument("--config-dir", type=Path, default=REPO / "configs/final/v1")
    parser.add_argument("--phase", choices=["fits", "layers", "all"], default="all")
    args = parser.parse_args()
    setup_logging()
    execute(args.root.resolve(), args.config_dir.resolve(), phase=args.phase)


if __name__ == "__main__":
    main()
