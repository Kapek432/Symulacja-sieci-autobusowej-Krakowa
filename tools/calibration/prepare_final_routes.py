"""Zamraża kwalifikację i budżety lokalnych fitów bez odczytu SELECT i TEST."""

import argparse
import logging
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.validation.final_freeze import qualify_routes
from krakbus.validation.scaleout_run import training_frame

logger = logging.getLogger(__name__)


def prepare(root):
    """Utrwala pokrycie wszystkich linii rozkładowych wyłącznie z CALIB."""
    training = root / "training"
    source = verify_snapshot(training)
    frame = training_frame(training)
    planned = pd.read_parquet(training / "plan.parquet", columns=["route_id"])
    policy = {
        "training_sha256": sha256(training / "snapshot.json"),
        "training_days": source["metadata"]["split"]["calib"],
        "min_good_arrivals": 200,
        "min_observed_days": 3,
        "sampler_seeds": [40301, 40302],
        "trials_per_restart": 64,
        "selection": "minimum_training_distance_after_two_complete_restarts",
        "includes_corridor_routes": True,
        "spatial_freeze_required_before_fit": True,
        "fallback": "frozen_group_model",
    }
    table = qualify_routes(
        frame,
        planned.route_id.astype(str).unique().tolist(),
        policy["training_days"],
        min_events=policy["min_good_arrivals"],
        min_days=policy["min_observed_days"],
    )
    target = create_snapshot(
        root,
        "route-plan",
        policy,
        {"coverage.parquet": table},
        {
            "training.json": training / "snapshot.json",
            "qualify.py": ROOT / "src/krakbus/validation/final_freeze.py",
            "prepare.py": Path(__file__).resolve(),
        },
    )
    logger.info("Kwalifikacja linii: %s", table.status.value_counts().to_dict())
    logger.info("SHA planu lokalnego: %s", sha256(target / "snapshot.json"))
    return target


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    args = parser.parse_args()
    setup_logging()
    prepare(args.root.resolve())


if __name__ == "__main__":
    main()
