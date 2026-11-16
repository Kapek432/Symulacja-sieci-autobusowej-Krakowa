"""Dopasowuje modele odniesienia i mierzy propagację GPS na zamrożonym CALIB."""

import argparse
import logging
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import (
    create_snapshot,
    load_network,
    sha256,
    verify_snapshot,
)
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.validation.baselines import fit_baselines
from krakbus.validation.inputs import _observation
from krakbus.validation.loops import loop_pairs

logger = logging.getLogger(__name__)


def run(root, registry_path):
    """Utrwala modele odniesienia oraz pary kolejnych kursów z CALIB."""
    training = root / "training"
    record = verify_snapshot(training)
    split = record["metadata"]["split"]
    if not split["calib"] or split["valid"]:
        raise ValueError("wymagana migawka wyłącznie CALIB")
    models = verify_snapshot(registry_path)
    if models["metadata"]["training_sha256"] != sha256(training / "snapshot.json"):
        raise ValueError("grupy pochodzą z innego treningu")
    registry = ModelRegistry.load(registry_path)
    settings = SimpleNamespace(
        calibration_days=split["calib"], model_mode="post_route_fit", min_training_n=30
    )
    metadata = {
        **vars(settings),
        "model_hashes": registry.hashes,
        "training_sha256": sha256(training / "snapshot.json"),
    }
    sources = {
        "producer.py": Path(__file__).resolve(),
        "baselines.py": ROOT / "src/krakbus/validation/baselines.py",
        "loops.py": ROOT / "src/krakbus/validation/loops.py",
        "groups.yaml": registry_path / "groups.yaml",
    }
    output = root / "baselines"
    if output.exists():
        old = verify_snapshot(output)
        if old["metadata"] != metadata or old["sources"] != {
            name: sha256(path) for name, path in sources.items()
        }:
            raise ValueError("zmienione wejścia modeli odniesienia")
        return output

    frames, pairs = [], []
    for day in split["calib"]:
        net = load_network(training, day)
        plan = plan_frame(net)
        ordered = plan.groupby(KEY[:2], sort=False)
        plan["next_sequence"] = ordered.stop_sequence.shift(-1)
        plan["to_stop"] = ordered.stop_id.shift(-1)
        raw = pd.read_parquet(training / f"raw/events/{day}.parquet")
        observed = _observation(raw, plan)
        frames.append(
            observed[
                KEY
                + [
                    "route_id",
                    "stop_id",
                    "to_stop",
                    "next_sequence",
                    "position",
                    "dep_s",
                    "arr_delay_s",
                    "dep_delay_s",
                ]
            ]
        )
        predecessors = net.trips[["prev_trip", "layover_in_s"]]
        loop_plan = plan.join(predecessors, on="trip_id")
        for same in (False, True):
            matches = loop_pairs(loop_plan, observed, require_same_vehicle=same)
            matches["prev_route_id"] = matches.prev_trip.map(net.trips.route_id)
            pairs.append(
                matches[
                    [
                        "service_date",
                        "route_id",
                        "prev_route_id",
                        "reserve_s",
                        "end_delay_s",
                        "dep_delay_s",
                    ]
                ].assign(require_same_vehicle=same)
            )
        logger.info("Przygotowano CALIB %s", day)
    fitted = fit_baselines(
        pd.concat(frames, ignore_index=True), registry.assignments, settings
    )
    links = pd.concat(pairs, ignore_index=True)
    links["reserve_bin_min"] = pd.cut(
        links.reserve_s,
        [0, 300, 600, 900, float("inf")],
        right=False,
        labels=["0-<5", "5-<10", "10-<15", "15+"],
    )
    links["end_delay_bin_min"] = pd.cut(
        links.end_delay_s,
        [-float("inf"), 300, 600, float("inf")],
        right=False,
        labels=["<5", "5-<10", "10+"],
    )
    variants = pd.concat(
        [
            links.assign(scope="all"),
            links.loc[links.route_id.ne("704") & links.prev_route_id.ne("704")].assign(
                scope="without_704"
            ),
        ],
        ignore_index=True,
    )
    daily = (
        variants.assign(delayed=variants.dep_delay_s.ge(120))
        .groupby(
            [
                "scope",
                "require_same_vehicle",
                "service_date",
                "reserve_bin_min",
                "end_delay_bin_min",
            ],
            observed=True,
        )
        .delayed.agg(n_pairs="size", n_delayed="sum")
        .reset_index()
    )
    output = create_snapshot(
        root,
        "baselines",
        metadata,
        {
            "ar.parquet": fitted["ar"],
            "increments.parquet": fitted["increments"][
                ["route_id", "stop_id", "to_stop", "hour", "group", "increment"]
            ],
            "starts.parquet": fitted["starts"][
                ["route_id", "group", "hour", "initial_delay_s"]
            ],
            "gps-propagation-daily.parquet": daily,
        },
        sources,
    )
    logger.info(
        "Gotowe modele AR: %d, przyrosty: %d, początki: %d",
        len(fitted["ar"]),
        len(fitted["increments"]),
        len(fitted["starts"]),
    )
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--registry", type=Path, default=ROOT / "configs/final/v1/spatial"
    )
    args = parser.parse_args()
    setup_logging()
    run(args.root.resolve(), args.registry.resolve())
