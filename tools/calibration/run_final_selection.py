"""Porównuje modele na pełnych dobach SELECT, z niezmiennymi wynikami dziennymi."""

import argparse
import json
import logging
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.calib.summary import KEY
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
from krakbus.validation.baselines import iter_baseline
from krakbus.validation.final_metrics import score_arrivals
from krakbus.validation.inputs import _observation
from krakbus.validation.predict import simulate_variant

logger = logging.getLogger(__name__)
VARIANTS = ("schedule", "ar", "empirical", "m3", "no_u", "no_chains")


def score_stream(arrivals, frames, seeds):
    """Ocena na wspólnych kluczach z jednym przebiegiem w pamięci."""
    keys = pd.MultiIndex.from_frame(arrivals[KEY])
    total = np.zeros(len(keys))
    replications = []
    for seed, forecast in zip(seeds, frames, strict=True):
        values = forecast.set_index(KEY).arr_delay_s.reindex(keys).to_numpy(dtype=float)
        if not np.isfinite(values).all():
            raise ValueError(f"niekompletna prognoza dla repliki {seed}")
        total += values
        pred = arrivals[KEY].assign(arr_delay_s=values, replication=seed)
        _, per_run = score_arrivals(arrivals, pred, [seed])
        replications.append(per_run)
    mean_pred = arrivals[KEY].assign(arr_delay_s=total / len(seeds), replication=0)
    mean, _ = score_arrivals(arrivals, mean_pred, [0])
    return mean, pd.concat(replications, ignore_index=True)


def compare(net, observed, registry, fitted, seeds, min_n, cohort):
    """Zwraca metryki sześciu wariantów i pokrycie aktywnych linii."""
    routes = sorted(net.trips.route_id.astype(str).unique())
    arrivals = observed.loc[
        np.isfinite(observed.arr_delay_s), KEY + ["arr_delay_s", "route_id"]
    ]
    if arrivals.empty:
        raise ValueError(f"brak przyjazdów GPS dla {net.service_date}")
    cfg, origins = registry.resolve(routes)
    cfg = replace(cfg, boundary="zero")
    day = net.service_date
    protocol = SimpleNamespace(
        cohorts=[(cohort, [day])],
        cohort_for=lambda _: cohort,
        routes=routes,
        seeds=seeds,
        min_training_n=min_n,
        model_mode="post_route_fit",
    )
    inputs = SimpleNamespace(networks={day: net})
    means, replications = [], []
    for variant in VARIANTS:
        if variant in {"schedule", "ar", "empirical"}:
            frames = iter_baseline(fitted, variant, inputs, protocol)
        else:
            frames = (
                simulate_variant(
                    net,
                    cfg,
                    routes,
                    CalibrationContext.day_seed(seed, day),
                    None,
                    variant,
                )
                for seed in seeds
            )
        mean, runs = score_stream(arrivals, frames, seeds)
        means.append(mean.assign(variant=variant))
        replications.append(runs.assign(variant=variant))
        logger.info("%s %s: %d przyjazdów", day, variant, len(arrivals))
    status = pd.DataFrame({"route_id": routes})
    status["des_params"] = status.route_id.map(origins)
    status["n_gps"] = (
        status.route_id.map(arrivals.route_id.value_counts()).fillna(0).astype(int)
    )
    return {
        "mean-forecast.parquet": pd.concat(means, ignore_index=True),
        "replications.parquet": pd.concat(replications, ignore_index=True),
        "coverage.parquet": status,
    }


def ranking(scores):
    """Waży doby jednakowo po obliczeniu RMSE po zdarzeniach danej doby."""
    weighted = scores.assign(
        total_sq=scores.n * scores.rmse_s.pow(2), total_abs=scores.n * scores.mae_s
    )
    days = weighted.groupby(["variant", "service_date"], as_index=False)[
        ["total_sq", "total_abs", "n"]
    ].sum()
    days["rmse_s"] = np.sqrt(days.total_sq / days.n)
    days["mae_s"] = days.total_abs / days.n
    return (
        days.groupby("variant", as_index=False)
        .agg(
            mean_daily_rmse_s=("rmse_s", "mean"),
            mean_daily_mae_s=("mae_s", "mean"),
            n_days=("service_date", "size"),
            n_arrivals=("n", "sum"),
        )
        .sort_values(
            ["mean_daily_rmse_s", "mean_daily_mae_s", "variant"], ignore_index=True
        )
    )


def run(args):
    """Przelicza doby SELECT lub jeden pełnosieciowy smoke CALIB."""
    root = args.root.resolve()
    baseline_path, training = root / "baselines", root / "training"
    baseline = verify_snapshot(baseline_path)["metadata"]
    split = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]
    if args.registry:
        registry_path = args.registry
    elif args.calib_day:
        registry_path = ROOT / "configs/final/v1/spatial"
    else:
        local = json.loads((root / "local-fits/progress.json").read_text())
        registry_path = Path(local["registry"])
    registry_path = registry_path.resolve()
    verify_snapshot(registry_path)
    registry = ModelRegistry.load(registry_path)
    if args.calib_day:
        if args.calib_day not in split["calib"]:
            raise ValueError("próba techniczna wymaga doby CALIB")
        days, cohort = [args.calib_day], "calib"
    else:
        local = json.loads((root / "local-fits/progress.json").read_text())
        if (
            local["status"] != "complete"
            or local["accepted_routes"] != local["planned_routes"]
            or Path(local["registry"]).resolve() != registry_path
        ):
            raise ValueError("SELECT wymaga kompletnego rejestru po fitach lokalnych")
        days, cohort = split["selection"], "selection"
    if (
        baseline["training_sha256"] != sha256(training / "snapshot.json")
        or registry.hashes != baseline["model_hashes"]
        or set(days) & set(split["test"])
    ):
        raise ValueError("niezgodne źródła porównania")
    policy = ROOT / "configs/final/v1/spatial-evaluation.yaml"
    seeds = yaml.safe_load(policy.read_text())["seeds"]
    raw = root / "raw-inputs"
    identity = {
        "days": days,
        "cohort": cohort,
        "seeds": seeds,
        "variants": VARIANTS,
        "registry": sha256(registry_path / "snapshot.json"),
        "baselines": sha256(baseline_path / "snapshot.json"),
        "cohorts": sha256(root / "cohort-inputs/snapshot.json"),
        "raw": sha256(raw / "snapshot.json"),
        "runtime": runtime_fingerprint(
            ROOT, extra_files=(str(Path(__file__).resolve().relative_to(ROOT)),)
        ),
    }
    out = args.output or root / (
        f"comparison-calib-city-{days[0]}" if args.calib_day else "comparison-selection"
    )
    with exclusive_run(out):
        open_run(out, identity, resume=True)
        pending = [day for day in days if not completed_partition(out, day)]
        if pending:
            source = verify_snapshot(raw)
            static = raw / "static"
            feeds = {f"static/{p.name}" for p in static.glob("*.zip")}
            if feeds != {
                name for name in source["files"] if name.startswith("static/")
            }:
                raise ValueError("zmieniony zestaw archiwów GTFS")
            fitted = {
                name: pd.read_parquet(baseline_path / f"{name}.parquet")
                for name in ("ar", "starts", "increments")
            }
            fitted["assignments"] = registry.assignments
            index = None if args.calib_day else index_schedule(load_schedule(static))
            for day in pending:
                if args.calib_day:
                    verify_snapshot(training)
                    net = load_network(training, day)
                    path = training / f"raw/events/{day}.parquet"
                else:
                    net = build_network(index, day, "Europe/Warsaw")
                    path = root / f"cohort-inputs/events/{day}.parquet"
                observed = _observation(pd.read_parquet(path), plan_frame(net))
                write_partition(
                    out,
                    day,
                    compare(
                        net,
                        observed,
                        registry,
                        fitted,
                        seeds,
                        baseline["min_training_n"],
                        cohort,
                    ),
                )
        scores = pd.concat(
            [
                pd.read_parquet(out / "partitions" / day / "mean-forecast.parquet")
                for day in days
            ],
            ignore_index=True,
        )
        if not completed_partition(out, "summary"):
            write_partition(out, "summary", {"ranking.parquet": ranking(scores)})
        logger.info("Gotowe porównanie %s w %s", cohort, out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--calib-day")
    setup_logging()
    run(parser.parse_args())
