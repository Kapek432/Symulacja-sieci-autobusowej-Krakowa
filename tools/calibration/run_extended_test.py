"""Rozszerza końcowy TEST bez ponownej kalibracji i wyboru modelu."""

import argparse
import json
import logging
from pathlib import Path

import pandas as pd
import yaml
from run_final_selection import compare, ranking
from run_final_test import validate_decision

from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT, load_config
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
from krakbus.validation.final_freeze import qualify_days
from krakbus.validation.inputs import _observation

logger = logging.getLogger(__name__)
DECISION = ROOT / "configs/final/v1/selected-model.yaml"


def _check_extension(old, candidate):
    for name in old.keys() - {"test", "excluded"}:
        if candidate[name] != old[name]:
            raise ValueError(f"zmieniona kohorta {name}")
    added = sorted(set(candidate["test"]) - set(old["test"]))
    if (
        not added
        or not set(old["test"]) <= set(candidate["test"])
        or min(added) <= max(old["test"] + old["special_test"])
        or len(set(candidate["test"])) != len(candidate["test"])
    ):
        raise ValueError("TEST można wyłącznie rozszerzyć o późniejsze doby zwykłe")
    return added


def _prepare(base, intake, target, old, selected):
    candidate = yaml.safe_load((intake / "candidate-test-split.yaml").read_text())
    cohorts = candidate["cohorts"]
    added = _check_extension(old, cohorts)
    registry = pd.read_csv(
        intake / "observations/days.csv", dtype={"service_date": str}
    )
    rows = qualify_days(
        registry, candidate["decision"], load_config(intake / "observations.yaml")
    )
    if not set(added) <= set(rows.loc[rows.cohort.eq("test"), "service_date"]):
        raise ValueError("rozszerzenie zawiera dobę bez kwalifikacji")
    raw_base = base / "raw-inputs"
    raw_record = verify_snapshot(raw_base)
    cohort_base = base / "cohort-inputs"
    cohort_record = verify_snapshot(cohort_base)
    raw_files = {name: raw_base / name for name in raw_record["files"]}
    new = Path(load_config(intake / "observations.yaml").data.raw_dir)
    for pattern in ("static/*.zip", "vehicle_positions/date=*/*.parquet"):
        for path in new.glob(pattern):
            name = str(path.relative_to(new))
            if name in raw_files and sha256(path) != raw_record["files"][name]:
                raise ValueError(f"import próbuje zastąpić źródło {name}")
            raw_files[name] = path
    create_snapshot(
        target, "raw-inputs", {"base_raw_sha256": selected["raw"]}, {}, raw_files
    )
    files = {name: cohort_base / name for name in cohort_record["files"]}
    for day in added:
        for kind in ("events", "chains"):
            key = f"{kind}/{day}.parquet"
            files[key] = intake / "observations" / key
    files["extension/qualification.csv"] = intake / "qualification.csv"
    files["extension/candidate-test-split.yaml"] = intake / "candidate-test-split.yaml"
    files["extension/observations-manifest.json"] = (
        intake / "observations/manifest.json"
    )
    create_snapshot(
        target,
        "cohort-inputs",
        {
            **cohort_record["metadata"],
            "cohorts": cohorts,
            "base_cohort_sha256": selected["cohorts"],
            "raw_snapshot_sha256": sha256(target / "raw-inputs/snapshot.json"),
        },
        {},
        files,
    )
    return cohorts, added


def run(base, intake, target):
    """Przelicza nowe doby i tworzy jedną ocenę dla całej kohorty TEST."""
    frozen = base / "selected-model"
    decision = yaml.safe_load(DECISION.read_text())
    snapshot = verify_snapshot(frozen)
    if sha256(frozen / "snapshot.json") != decision["selected_model_snapshot_sha256"]:
        raise ValueError("niezgodna migawka wybranego modelu")
    selection = json.loads((frozen / "selection-run.json").read_text())["identity"]
    old = verify_snapshot(base / "cohort-inputs")["metadata"]["cohorts"]
    old_days = validate_decision(decision, snapshot["metadata"], selection, old)
    record = json.loads((base / "comparison-test/run.json").read_text())["identity"]
    if record["days"] != old_days or record["seeds"] != decision["seeds"]:
        raise ValueError("niezgodna wcześniejsza ocena")
    for folder, digest in {
        "cohort-inputs": selection["cohorts"],
        "raw-inputs": selection["raw"],
        "baselines": selection["baselines"],
        "selected-model/models": decision["registry_sha256"],
    }.items():
        if sha256(base / folder / "snapshot.json") != digest:
            raise ValueError(f"niezgodna migawka: {folder}")
    for name, digest in record["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError(f"kod oceny zmienił się: {name}")
    cohorts, added = _prepare(base, intake, target, old, selection)
    dates = validate_decision(decision, snapshot["metadata"], selection, cohorts)
    for name in ("selected-model", "baselines"):
        path = target / name
        if not path.exists():
            path.symlink_to(base / name, target_is_directory=True)
        if path.resolve() != (base / name).resolve():
            raise ValueError(f"inna ścieżka zamrożonych danych: {name}")
        verify_snapshot(path)
    extra = tuple(
        set(record["runtime"]) - {n for n in record["runtime"] if n.startswith("src/")}
    )
    identity = {
        **record,
        "days": dates,
        "raw": sha256(target / "raw-inputs/snapshot.json"),
        "cohorts": sha256(target / "cohort-inputs/snapshot.json"),
        "base_test_sha256": sha256(base / "comparison-test/run.json"),
        "reused_partitions": {
            day: sha256(base / f"comparison-test/partitions/{day}/snapshot.json")
            for day in old_days
        },
        "runtime": runtime_fingerprint(
            ROOT, extra_files=(*extra, str(Path(__file__).resolve().relative_to(ROOT)))
        ),
        "interpretation": "one_test_cohort_extended_after_original_evaluation",
    }
    out = target / "comparison-test"
    with exclusive_run(out):
        open_run(out, identity, resume=True)
        for day, digest in identity["reused_partitions"].items():
            source = base / f"comparison-test/partitions/{day}"
            if not completed_partition(base / "comparison-test", day):
                raise ValueError(f"nieprawidłowa partycja bazowa {day}")
            if not completed_partition(out, day):
                logger.info("Kopiowanie zweryfikowanej partycji %s", day)
                part = verify_snapshot(source)
                write_partition(
                    out,
                    day,
                    {},
                    sources={n: source / n for n in part["files"]},
                    expected_sources=part["files"],
                )
            if (
                verify_snapshot(out / "partitions" / day)["files"]
                != verify_snapshot(source)["files"]
            ):
                raise ValueError(f"nieprawidłowa kopia {day}: {digest}")
        missing = [day for day in added if not completed_partition(out, day)]
        if missing:
            index = index_schedule(load_schedule(target / "raw-inputs/static"))
            registry = ModelRegistry.load(frozen / "models")
            fitted = {
                kind: pd.read_parquet(base / f"baselines/{kind}.parquet")
                for kind in ("ar", "starts", "increments")
            }
            fitted["assignments"] = registry.assignments
            min_n = verify_snapshot(base / "baselines")["metadata"]["min_training_n"]
            for day in missing:
                logger.info("Ocena sześciu modeli, 30 losowań: %s", day)
                net = build_network(index, day, "Europe/Warsaw")
                events = pd.read_parquet(target / f"cohort-inputs/events/{day}.parquet")
                observed = _observation(events, plan_frame(net))
                write_partition(
                    out,
                    day,
                    compare(
                        net,
                        observed,
                        registry,
                        fitted,
                        decision["seeds"],
                        min_n,
                        dates[day],
                    ),
                )
        if not completed_partition(out, "summary"):
            frames = []
            for day, cohort in sorted(dates.items()):
                scores = pd.read_parquet(
                    out / "partitions" / day / "mean-forecast.parquet"
                )
                group = (
                    cohort
                    if cohort == "special_test"
                    else ("weekend" if pd.Timestamp(day).dayofweek >= 5 else "weekday")
                )
                frames.append(scores.assign(cohort=cohort, day_type=group))
            daily = pd.concat(frames, ignore_index=True)
            groups = [
                ranking(frame).assign(group=group)
                for group, frame in daily.groupby("day_type")
            ]
            groups.append(
                ranking(daily.loc[daily.cohort.eq("test")]).assign(
                    group="ordinary_test"
                )
            )
            summary = pd.concat(groups, ignore_index=True)
            summary["selected_des"] = summary.variant.eq(decision["chosen_des_variant"])
            write_partition(
                out,
                "summary",
                {"metrics.parquet": summary, "daily-line-metrics.parquet": daily},
            )
        logger.info("Gotowa jedna ocena TEST: %d dób", len(dates))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--intake", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    args = parser.parse_args()
    setup_logging()
    run(args.base.resolve(), args.intake.resolve(), args.target.resolve())
