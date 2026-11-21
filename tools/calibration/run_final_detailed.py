"""Końcowa ocena sześciu modeli według godzin, kierunku i pozycji, z kontrolą jakości GPS."""

import argparse
import json
import logging
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import run_final_distributions as base
from extended_test_inputs import build_network, reuse_prior_days
from run_final_distributions import verify_errors
from run_final_selection import VARIANTS

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.validation.baselines import iter_baseline
from krakbus.validation.inputs import _observation
from krakbus.validation.predict import simulate_variant

logger = logging.getLogger(__name__)


def aggregate_errors(error, codes, labels):
    """Agreguje błędy [s] przez sumy, zachowując wagi pojedynczych przyjazdów."""
    error = np.asarray(error, float)
    n = np.bincount(codes, minlength=len(labels))
    absolute = np.bincount(codes, weights=np.abs(error), minlength=len(labels))
    squared = np.bincount(codes, weights=error**2, minlength=len(labels))
    signed = np.bincount(codes, weights=error, minlength=len(labels))
    return pd.DataFrame(
        {
            "cell": labels,
            "n": n,
            "sum_abs_s": absolute,
            "sum_sq_s2": squared,
            "sum_error_s": signed,
            "mae_s": absolute / n,
            "rmse_s": np.sqrt(squared / n),
            "bias_s": signed / n,
        }
    )


def strata_scores(metadata, error):
    """Ocena średniej prognozy na wspólnej próbie; kierunki są etykietami GTFS w linii."""
    if len(metadata) != len(error) or not np.isfinite(error).all():
        raise ValueError("niezgodne błędy i metadane")
    route = metadata.route_id.astype(str)
    direction = metadata.direction_id.astype(str)
    hour = metadata.hour.astype(str)
    position = np.minimum(
        (metadata.position.to_numpy(float) * 5).astype(int), 4
    ).astype(str)
    dimensions = {
        "all": np.repeat("all", len(metadata)),
        "route": route,
        "hour": hour,
        "position": position,
        "route_direction": route + "|" + direction,
        "route_hour": route + "|" + hour,
        "route_position": route + "|" + position,
    }
    frames = []
    for kind, values in dimensions.items():
        codes, labels = pd.factorize(values, sort=True)
        frames.append(aggregate_errors(error, codes, labels).assign(kind=kind))
    return pd.concat(frames, ignore_index=True)


def quality_masks(metadata, suspect):
    """Definiuje cztery stałe próby, niezależne od prognoz lub błędów modeli."""
    keys = pd.MultiIndex.from_frame(metadata[KEY])
    endpoints = suspect[["service_date", "prev_trip", "prev_sequence"]].rename(
        columns={"prev_trip": "trip_id", "prev_sequence": "stop_sequence"}
    )
    trips = set(suspect.trip_id) | set(suspect.prev_trip)
    severe = suspect.loc[suspect.timing_status.eq("disjoint_intervals")]
    severe_trips = set(severe.trip_id) | set(severe.prev_trip)
    return {
        "all": np.ones(len(metadata), bool),
        "without_reversed_arrivals": ~keys.isin(pd.MultiIndex.from_frame(endpoints)),
        "without_reversed_trips": ~metadata.trip_id.isin(trips).to_numpy(),
        "without_disjoint_trips": ~metadata.trip_id.isin(severe_trips).to_numpy(),
    }


def evaluate_day(root, output, audit, day, cohort, seeds):
    """Odtwarza prognozy, kontroluje główny TEST i utrwala średnie potrzebne do publikacji."""
    root, output, audit = Path(root), Path(output), Path(audit)
    net = build_network(base._CACHE["index"], day, "Europe/Warsaw")
    raw = pd.read_parquet(root / "cohort-inputs/events" / (day + ".parquet"))
    observed = _observation(raw, plan_frame(net))
    meta = observed.loc[
        np.isfinite(observed.arr_delay_s),
        KEY + ["route_id", "direction_id", "arr_s", "position", "arr_delay_s"],
    ].reset_index(drop=True)
    meta["hour"] = (meta.arr_s // 3600 % 24).astype(int)
    keys = pd.MultiIndex.from_frame(meta[KEY])
    gps = meta.arr_delay_s.to_numpy(float)
    if keys.has_duplicates or not len(meta):
        raise ValueError("niepoprawne wsparcie GPS")
    suspect = pd.read_parquet(audit / "partitions" / day / "suspect.parquet")
    masks = quality_masks(meta, suspect)
    route_codes, route_labels = pd.factorize(meta.route_id, sort=True)
    routes = sorted(net.trips.route_id.astype(str).unique())
    cfg, _ = base._CACHE["registry"].resolve(routes)
    cfg = replace(cfg, boundary="zero")
    protocol = SimpleNamespace(
        cohorts=[(cohort, [day])],
        cohort_for=lambda _: cohort,
        routes=routes,
        seeds=seeds,
        min_training_n=base._CACHE["min_n"],
        model_mode="post_route_fit",
    )
    inputs = SimpleNamespace(networks={day: net})
    strata, quality, checks, replica_tables = [], [], [], []
    means = meta.copy()
    sample_events = None
    reference = root / "comparison-test/partitions" / day
    expected = pd.concat(
        [
            pd.read_parquet(reference / "mean-forecast.parquet").assign(replication=-1),
            pd.read_parquet(reference / "replications.parquet"),
        ],
        ignore_index=True,
    )
    for variant in VARIANTS:
        total = np.zeros(len(meta))
        if variant in {"schedule", "ar", "empirical"}:
            frames = iter_baseline(base._CACHE["fitted"], variant, inputs, protocol)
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
        per_route = []
        for i, (seed, frame) in enumerate(zip(seeds, frames, strict=True)):
            if frame.duplicated(KEY).any():
                raise ValueError("duplikaty prognoz")
            values = frame.set_index(KEY).arr_delay_s.reindex(keys).to_numpy(float)
            if not np.isfinite(values).all():
                raise ValueError("utrata wspólnego wsparcia GPS")
            total += values
            scores = (
                aggregate_errors(values - gps, route_codes, route_labels)
                .rename(columns={"cell": "route_id"})
                .assign(service_date=day, variant=variant, replication=seed)
            )
            per_route.append(scores)
            if variant == "m3" and seed == seeds[0]:
                sample_events = frame
            atomic_write_bytes(
                output / ("progress-" + day + ".json"),
                json.dumps(
                    {
                        "variant": variant,
                        "completed_seeds": i + 1,
                        "planned_seeds": len(seeds),
                    }
                ).encode(),
            )
        mean = total / len(seeds)
        means["pred_" + variant] = mean
        error = mean - gps
        strata.append(strata_scores(meta, error).assign(variant=variant))
        for name, mask in masks.items():
            if not mask.any():
                raise ValueError("pusta próba analizy wrażliwości")
            quality.append(
                aggregate_errors(
                    error[mask], np.zeros(int(mask.sum()), int), ["all"]
                ).assign(variant=variant, quality_scope=name)
            )
        actual_mean = (
            aggregate_errors(error, route_codes, route_labels)
            .rename(columns={"cell": "route_id"})
            .assign(service_date=day, variant=variant, replication=-1)
        )
        actual = pd.concat([*per_route, actual_mean], ignore_index=True)
        identity = ["service_date", "route_id", "variant", "replication"]
        target = (
            expected.loc[expected.variant.eq(variant)].set_index(identity).sort_index()
        )
        actual = actual.set_index(identity).sort_index()
        if not actual.index.equals(target.index):
            raise ValueError("różne klucze oceny względem głównego TEST")
        checks.append(
            {
                "variant": variant,
                "max_error_s": verify_errors(actual, target),
                "n_arrivals": len(meta),
            }
        )
        replica_tables.extend(per_route)
    tables = {
        "strata.parquet": pd.concat(strata, ignore_index=True).assign(
            day=day, cohort=cohort
        ),
        "quality.parquet": pd.concat(quality, ignore_index=True).assign(
            day=day, cohort=cohort
        ),
        "reproduction.parquet": pd.DataFrame(checks),
        "mean-predictions.parquet": means,
        "replications.parquet": pd.concat(replica_tables, ignore_index=True),
        "example-m3-events.parquet": sample_events,
    }
    write_partition(output, day, tables)
    return day


def run(root, output, audit, jobs):
    """Wymaga kompletnego audytu; nie uczy ani nie wybiera modeli na TEST."""
    reference_path = root / "comparison-test/run.json"
    reference = json.loads(reference_path.read_text())["identity"]
    audit_contract = json.loads((audit / "run.json").read_text())["identity"]
    if audit_contract["cohorts_sha256"] != reference["cohorts"]:
        raise ValueError("audyt pochodzi z innych obserwacji")
    for folder, key in [
        ("raw-inputs", "raw"),
        ("cohort-inputs", "cohorts"),
        ("baselines", "baselines"),
        ("selected-model", "model_selection_sha256"),
    ]:
        verify_snapshot(root / folder)
        if sha256(root / folder / "snapshot.json") != reference[key]:
            raise ValueError("zmienione wejście TEST: " + folder)
    for name, digest in reference["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("zmieniony kod głównego TEST")
    sources = {}
    for day in reference["days"]:
        if not completed_partition(audit, day):
            raise ValueError("brak audytu dnia " + day)
        if not completed_partition(root / "comparison-test", day):
            raise ValueError("brak referencji TEST")
        sources[day] = sha256(audit / "partitions" / day / "snapshot.json")
    identity = {
        "days": reference["days"],
        "seeds": reference["seeds"],
        "variants": list(VARIANTS),
        "reference_run_sha256": sha256(reference_path),
        "audit_run_sha256": sha256(audit / "run.json"),
        "audit_days": sources,
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/calibration/run_final_detailed.py",
                "tools/calibration/run_final_distributions.py",
                "tools/calibration/run_final_selection.py",
                "tools/calibration/run_final_test.py",
            ),
        ),
        "position_bins": 5,
        "uv_lock": sha256(ROOT / "uv.lock"),
        "numpy": np.__version__,
        "pandas": pd.__version__,
        "interpretation": "fixed_model_post_test_diagnostics_no_selection",
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            ("seeds", "variants", "position_bins", "uv_lock", "numpy", "pandas"),
        )
        pending = [d for d in reference["days"] if not completed_partition(output, d)]

        def progress(status):
            atomic_write_bytes(
                output / "progress.json",
                json.dumps(
                    {
                        "status": status,
                        "completed_days": sum(
                            completed_partition(output, d) for d in reference["days"]
                        ),
                        "planned_days": len(reference["days"]),
                    }
                ).encode(),
            )

        progress("running")
        with ProcessPoolExecutor(
            max_workers=jobs, initializer=base._init_worker, initargs=(str(root),)
        ) as pool:
            futures = [
                pool.submit(
                    evaluate_day,
                    str(root),
                    str(output),
                    str(audit),
                    day,
                    cohort,
                    reference["seeds"],
                )
                for day, cohort in reference["days"].items()
                if day in pending
            ]
            try:
                for future in as_completed(futures):
                    logger.info("Ukończono %s", future.result())
                    progress("running")
            except BaseException:
                progress("failed")
                for future in futures:
                    future.cancel()
                raise
        progress("complete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jobs", type=int, choices=[1, 2], default=2)
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.out or args.root / "comparison-detailed-test-v1",
        args.audit or args.root / "chronology-audit-v1",
        args.jobs,
    )
