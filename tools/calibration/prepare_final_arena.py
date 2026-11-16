"""Przygotowuje planową ofertę do Areny z profili GTFS zamrożonych dób CALIB."""

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.snapshot import create_snapshot, load_network, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.new_line_audit import resource_record
from krakbus.scenarios.new_line_budget import match_budget
from krakbus.scenarios.new_line_profiles import (
    build_donor_profiles,
    load_new_line_design,
)
from krakbus.scenarios.new_line_schedule import assign_added_blocks, build_new_line
from krakbus.sim.network import build_network


def run(root):
    """Utrwala czasy dawców, koszty planowe i dobór wzmocnienia na zwykłych dobach TEST."""
    training = root / "training"
    meta = verify_snapshot(training)["metadata"]
    raw = root / "raw-inputs"
    verify_snapshot(raw)
    cohort = root / "cohort-inputs/snapshot.json"
    days = json.loads(cohort.read_text())["metadata"]["cohorts"]
    if meta["split"]["calib"] != days["calib"] or set(days["test"]) & set(
        days["calib"]
    ):
        raise ValueError("niezgodne role dni scenariusza")
    design_path = ROOT / "docs/experiments/M5_S6_PROTOKOL.yaml"
    config = ROOT / "configs/final/v1/calibration.yaml"
    design = load_new_line_design(design_path)
    settings = yaml.safe_load(config.read_text())["scenarios"]["new_line"]
    design["settings"] = settings
    profiles = build_donor_profiles(
        {day: load_network(training, day) for day in days["calib"]},
        design["pieces"],
        bin_s=settings["bin_s"],
    )
    index = index_schedule(load_schedule(raw / "static"))
    minimum = settings["min_turnaround_s"]
    results = []
    for day in days["test"]:
        net = build_network(index, day, "Europe/Warsaw")
        for headway in sorted(settings["headways_s"]):
            target, lineage = build_new_line(net, profiles, design, headway)
            ids = tuple(lineage.loc[lineage.action.eq("inserted"), "trip_id"])
            target = assign_added_blocks(target, ids, minimum)
            cost = resource_record(target, ids)
            _, strengthened, match = match_budget(
                net, cost["occupied_hours"], design, minimum
            )
            results.append(
                {
                    "service_date": day,
                    "headway_s": headway,
                    **cost,
                    "strengthening_trips": int(
                        strengthened.action.eq("inserted").sum()
                    ),
                    "strengthening_hours": match["occupied_hours"],
                    "relative_mismatch": match["relative_mismatch"],
                    "budget_matched": match["budget_matched"],
                    "every": json.dumps(match["every"], sort_keys=True),
                }
            )
    return create_snapshot(
        root,
        "scenario-arena-gtfs",
        {
            "inputs": "schedule_only",
            "calib_days": days["calib"],
            "test_days": days["test"],
            "turnaround_s": minimum,
            "budget_tolerance": settings["budget_tolerance"],
        },
        {"profiles.parquet": profiles, "costs.parquet": pd.DataFrame(results)},
        {
            "producer.py": Path(__file__).resolve(),
            "design.yaml": design_path,
            "config.yaml": config,
            "training.json": training / "snapshot.json",
            "raw.json": raw / "snapshot.json",
            "cohort.json": cohort,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    run(parser.parse_args().root.resolve())
