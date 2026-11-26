"""Sprawdza porównanie sześciu wariantów na jednej wspólnej dobie CALIB."""

import argparse
import logging
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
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
from krakbus.validation.baselines import predict_baseline
from krakbus.validation.final_metrics import score_arrivals
from krakbus.validation.inputs import _observation
from krakbus.validation.predict import simulate_variant

logger = logging.getLogger(__name__)


def compare_day(net, observed, registry, routes, seeds, fitted, min_training_n):
    """Liczy metryki wszystkich wariantów na identycznych przyjazdach i replikacjach."""
    day = net.service_date
    scope = SimpleNamespace(
        cohorts=[("calib", [day])],
        cohort_for=lambda _: "calib",
        routes=routes,
        seeds=seeds,
        min_training_n=min_training_n,
        model_mode="post_route_fit",
    )
    arrivals = observed.loc[
        observed.route_id.isin(routes) & np.isfinite(observed.arr_delay_s)
    ]
    # Symulujemy całą sieć dnia, także poprzednie kursy poza raportowanymi liniami.
    network_routes = sorted(net.trips.route_id.astype(str).unique())
    cfg, _ = registry.resolve(network_routes)
    cfg = replace(cfg, boundary="zero")
    columns = KEY + ["arr_delay_s", "replication"]
    means, individual = [], []
    for variant in ["schedule", "ar", "empirical", "m3", "no_u", "no_chains"]:
        if variant in {"schedule", "ar", "empirical"}:
            pred = predict_baseline(
                fitted, variant, SimpleNamespace(networks={day: net}), scope
            )
        else:
            pred = pd.concat(
                [
                    simulate_variant(
                        net,
                        cfg,
                        network_routes,
                        CalibrationContext.day_seed(seed, day),
                        None,
                        variant,
                    )
                    .loc[
                        lambda frame: frame.route_id.isin(routes), KEY + ["arr_delay_s"]
                    ]
                    .assign(replication=seed)
                    for seed in seeds
                ],
                ignore_index=True,
            )
        mean, runs = score_arrivals(arrivals, pred[columns], seeds)
        means.append(mean.assign(variant=variant))
        individual.append(runs.assign(variant=variant))
        logger.info(
            "%s: %d przyjazdów, %d replikacji", variant, len(arrivals), len(seeds)
        )
    return pd.concat(means, ignore_index=True), pd.concat(individual, ignore_index=True)


def run(root, registry_path, day, routes):
    """Weryfikuje wejścia i zamraża techniczny wynik porównania na CALIB."""
    training, baselines = root / "training", root / "baselines"
    train = verify_snapshot(training)["metadata"]["split"]
    if day not in train["calib"] or train["valid"]:
        raise ValueError("próba techniczna wymaga dnia CALIB")
    baseline = verify_snapshot(baselines)["metadata"]
    verify_snapshot(registry_path)
    registry = ModelRegistry.load(registry_path)
    if (
        baseline["training_sha256"] != sha256(training / "snapshot.json")
        or baseline["model_hashes"]["groups.yaml"] != registry.hashes["groups.yaml"]
    ):
        raise ValueError("niezgodne modele odniesienia")
    seeds = list(range(60101, 60131))
    net = load_network(training, day)
    raw = pd.read_parquet(training / f"raw/events/{day}.parquet")
    observed = _observation(raw, plan_frame(net))
    fitted = {
        name: pd.read_parquet(baselines / f"{name}.parquet")
        for name in ["ar", "starts", "increments"]
    }
    fitted["assignments"] = registry.assignments
    mean, runs = compare_day(
        net, observed, registry, routes, seeds, fitted, baseline["min_training_n"]
    )
    output = create_snapshot(
        root,
        "comparison-calib-smoke",
        {
            "day": day,
            "routes": routes,
            "seeds": seeds,
            "purpose": "technical_smoke_only",
            "training_sha256": baseline["training_sha256"],
            "model_hashes": registry.hashes,
        },
        {"mean-forecast.parquet": mean, "replications.parquet": runs},
        {
            "producer.py": Path(__file__).resolve(),
            "baseline.json": baselines / "snapshot.json",
            "registry.json": registry_path / "snapshot.json",
            "metrics.py": ROOT / "src/krakbus/validation/final_metrics.py",
        },
    )
    logger.info("Zapisano %s", output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--registry", type=Path, default=ROOT / "configs/final/v1/spatial"
    )
    parser.add_argument("--day", default="2026-10-05")
    parser.add_argument("--routes", nargs="+", default=["179"])
    args = parser.parse_args()
    setup_logging()
    run(args.root.resolve(), args.registry.resolve(), args.day, args.routes)
