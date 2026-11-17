"""Ocenia zamrożony model i punkty odniesienia na pięciu zwykłych i trzech nietypowych dobach TEST."""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd
import yaml
from run_final_selection import compare, ranking

from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.validation.inputs import _observation

logger = logging.getLogger(__name__)


def validate_decision(decision, frozen, selection, cohorts):
    """Sprawdza tożsamość wyboru i rozłączność dni przed odczytem opóźnień TEST."""
    expected = {
        k: v for k, v in decision.items() if k != "selected_model_snapshot_sha256"
    }
    if expected != frozen:
        raise ValueError("decyzja różni się od zamrożonego wyboru")
    if decision["chosen_des_variant"] not in {"m3", "no_u"}:
        raise ValueError("nieobsługiwany wybrany wariant DES")
    if (
        decision["test_outcomes_used"]
        or decision["selection_days"] != cohorts["selection"]
        or decision["selection_days"] != selection["days"]
        or decision["seeds"] != selection["seeds"]
    ):
        raise ValueError("niezgodny protokół wyboru przed TEST")
    dates = cohorts["test"] + cohorts["special_test"]
    if len(dates) != len(set(dates)) or set(dates) & set(
        cohorts["calib"] + decision["selection_days"]
    ):
        raise ValueError("nakładające się doby TEST")
    return {
        **dict.fromkeys(cohorts["test"], "test"),
        **dict.fromkeys(cohorts["special_test"], "special_test"),
    }


def run(root, decision_path, output):
    """Wykonuje wznawialną ocenę bez zmiany wybranego wariantu i parametrów."""
    frozen_path = root / "selected-model"
    decision = yaml.safe_load(decision_path.read_text())
    record = verify_snapshot(frozen_path)
    if (
        sha256(frozen_path / "snapshot.json")
        != decision["selected_model_snapshot_sha256"]
    ):
        raise ValueError("inna migawka wybranego modelu")
    selection = json.loads((frozen_path / "selection-run.json").read_text())["identity"]
    cohorts = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]
    dates = validate_decision(decision, record["metadata"], selection, cohorts)
    registry_path = frozen_path / "models"
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != decision["registry_sha256"]:
        raise ValueError("inny rejestr niż w decyzji SELECT")
    registry = ModelRegistry.load(registry_path)
    baseline_path = root / "baselines"
    verify_snapshot(baseline_path)
    if sha256(baseline_path / "snapshot.json") != selection["baselines"]:
        raise ValueError("inne modele odniesienia niż w SELECT")
    if sha256(root / "cohort-inputs/snapshot.json") != selection["cohorts"]:
        raise ValueError("inny podział kohort niż w SELECT")
    raw = root / "raw-inputs"
    if sha256(raw / "snapshot.json") != selection["raw"]:
        raise ValueError("inne źródła niż w SELECT")
    for name, checksum in selection["runtime"].items():
        if sha256(ROOT / name) != checksum:
            raise ValueError("zmieniony kod oceny względem SELECT: " + name)
    extra = (
        "tools/calibration/run_final_selection.py",
        str(Path(__file__).resolve().relative_to(ROOT)),
    )
    identity = {
        "days": dates,
        "seeds": decision["seeds"],
        "chosen_des_variant": decision["chosen_des_variant"],
        "model_selection_sha256": sha256(frozen_path / "snapshot.json"),
        "decision_sha256": sha256(decision_path),
        "baselines": selection["baselines"],
        "cohorts": selection["cohorts"],
        "raw": selection["raw"],
        "runtime": runtime_fingerprint(ROOT, extra_files=extra),
        "interpretation": "fixed_model_test_after_selection",
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        pending = [day for day in sorted(dates) if not completed_partition(output, day)]
        if pending:
            verify_snapshot(raw)
            static = raw / "static"
            source = json.loads((raw / "snapshot.json").read_text())
            feeds = {f"static/{p.name}" for p in static.glob("*.zip")}
            if feeds != {
                name for name in source["files"] if name.startswith("static/")
            }:
                raise ValueError("zmieniony zestaw GTFS")
            index = index_schedule(load_schedule(static))
            fitted = {
                name: pd.read_parquet(baseline_path / f"{name}.parquet")
                for name in ("ar", "starts", "increments")
            }
            fitted["assignments"] = registry.assignments
            baseline_meta = json.loads((baseline_path / "snapshot.json").read_text())[
                "metadata"
            ]
            for day in pending:
                done = sum(completed_partition(output, d) for d in dates)
                progress = {
                    "stage": "test_evaluation",
                    "status": "running",
                    "day": day,
                    "cohort": dates[day],
                    "completed_days": done,
                    "planned_days": len(dates),
                    "chosen_des_variant": decision["chosen_des_variant"],
                }
                (output / "progress.json").write_text(
                    json.dumps(progress, indent=2) + "\n"
                )
                net = build_network(index, day, "Europe/Warsaw")
                events = pd.read_parquet(root / f"cohort-inputs/events/{day}.parquet")
                observed = _observation(events, plan_frame(net))
                tables = compare(
                    net,
                    observed,
                    registry,
                    fitted,
                    decision["seeds"],
                    baseline_meta["min_training_n"],
                    dates[day],
                )
                write_partition(output, day, tables)
        if not completed_partition(output, "summary"):
            frames = []
            for day, cohort in sorted(dates.items()):
                scores = pd.read_parquet(
                    output / "partitions" / day / "mean-forecast.parquet"
                )
                group = (
                    "special_test"
                    if cohort == "special_test"
                    else ("weekend" if pd.Timestamp(day).dayofweek >= 5 else "weekday")
                )
                frames.append(scores.assign(cohort=cohort, day_type=group))
            all_scores = pd.concat(frames, ignore_index=True)
            summaries = []
            for group, frame in all_scores.groupby("day_type", sort=True):
                summaries.append(ranking(frame).assign(group=group))
            summaries.append(
                ranking(all_scores.loc[all_scores.cohort.eq("test")]).assign(
                    group="ordinary_test"
                )
            )
            summary = pd.concat(summaries, ignore_index=True)
            summary["selected_des"] = summary.variant.eq(decision["chosen_des_variant"])
            write_partition(
                output,
                "summary",
                {
                    "metrics.parquet": summary,
                    "daily-line-metrics.parquet": all_scores,
                },
            )
        (output / "progress.json").write_text(
            json.dumps(
                {
                    "stage": "test_evaluation",
                    "status": "complete",
                    "completed_days": len(dates),
                    "planned_days": len(dates),
                    "chosen_des_variant": decision["chosen_des_variant"],
                    "summary_sha256": sha256(
                        output / "partitions/summary/snapshot.json"
                    ),
                },
                indent=2,
            )
            + "\n"
        )
        logger.info("Końcowa ocena TEST gotowa w %s", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    setup_logging()
    run(
        args.root.resolve(),
        args.decision.resolve(),
        args.output or args.root / "comparison-test",
    )
