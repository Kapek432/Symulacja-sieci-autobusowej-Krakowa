"""Rozkłady opóźnień całej sieci na identycznym wsparciu końcowego TEST."""

import argparse
import json
import logging
import resource
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml
from extended_test_inputs import (
    build_network,
    evaluation_index,
    reuse_prior_days,
    source_lineage,
)
from run_final_selection import VARIANTS
from run_final_test import validate_decision

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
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
_CACHE = {}


def describe(values):
    """Opisuje podpisane i bezwzględne opóźnienie [s], z progami ściśle ponad limit."""
    values = np.asarray(values, dtype=float)
    if not len(values) or not np.isfinite(values).all():
        raise ValueError("wymagana niepusta próba skończonych opóźnień")
    median, q90, q99 = np.quantile(values, [0.5, 0.9, 0.99])
    abs90, abs99 = np.quantile(np.abs(values), [0.9, 0.99])
    return {
        "n_values": len(values),
        "median_delay_s": float(median),
        "q90_delay_s": float(q90),
        "q99_delay_s": float(q99),
        "q90_abs_delay_s": float(abs90),
        "q99_abs_delay_s": float(abs99),
        "early_pct": float(100 * (values < 0).mean()),
        "early_over1min_pct": float(100 * (values < -60).mean()),
        "late_over5min_pct": float(100 * (values > 300).mean()),
        "late_over10min_pct": float(100 * (values > 600).mean()),
    }


def verify_errors(measured, expected):
    """Porównuje błędy i liczebności z TEST, niezależnie od nullable dtype Pandas."""
    np.testing.assert_array_equal(
        measured.n.to_numpy(dtype=np.int64), expected.n.to_numpy(dtype=np.int64)
    )
    columns = ["mae_s", "rmse_s", "bias_s"]
    actual = measured[columns].to_numpy(dtype=float)
    reference = expected[columns].to_numpy(dtype=float)
    np.testing.assert_allclose(actual, reference, atol=1e-6, rtol=0)
    return float(np.max(np.abs(actual - reference)))


def _init_worker(root):
    root = Path(root)
    registry = ModelRegistry.load(root / "selected-model/models")
    fitted = {
        name: pd.read_parquet(root / "baselines" / (name + ".parquet"))
        for name in ("ar", "starts", "increments")
    }
    fitted["assignments"] = registry.assignments
    meta = json.loads((root / "baselines/snapshot.json").read_text())["metadata"]
    _CACHE.update(
        index=evaluation_index(root),
        registry=registry,
        fitted=fitted,
        min_n=meta["min_training_n"],
    )


def _write_progress(output, day, **record):
    folder = output / "day-progress"
    folder.mkdir(exist_ok=True)
    atomic_write_bytes(
        folder / (day + ".json"), (json.dumps(record, indent=2) + "\n").encode()
    )


def evaluate_day(root, output, day, cohort, seeds):
    """Odtwarza te same prognozy i kontroluje zgodność błędów z oceną TEST."""
    root, output = Path(root), Path(output)
    net = build_network(_CACHE["index"], day, "Europe/Warsaw")
    raw = pd.read_parquet(root / "cohort-inputs/events" / (day + ".parquet"))
    observed = _observation(raw, plan_frame(net))
    observed = observed.loc[
        np.isfinite(observed.arr_delay_s), KEY + ["route_id", "arr_delay_s"]
    ].reset_index(drop=True)
    keys = pd.MultiIndex.from_frame(observed[KEY])
    if observed.empty or keys.has_duplicates:
        raise ValueError("niepoprawne przyjazdy GPS")
    routes = sorted(net.trips.route_id.astype(str).unique())
    cfg, _ = _CACHE["registry"].resolve(routes)
    cfg = replace(cfg, boundary="zero")
    gps = observed.arr_delay_s.to_numpy(float)
    groups = {
        "__all__": np.arange(len(observed)),
        **observed.groupby("route_id").indices,
    }
    reference_path = root / "comparison-test/partitions" / day
    if not completed_partition(root / "comparison-test", day):
        raise ValueError("brak referencji końcowego TEST")
    reference = pd.read_parquet(reference_path / "replications.parquet")
    mean_reference = pd.read_parquet(reference_path / "mean-forecast.parquet")
    distributions, replications, checks = [], [], []
    for route, positions in groups.items():
        distributions.append(
            {
                "route_id": route,
                "variant": "gps",
                "representation": "observed",
                "n_arrivals": len(positions),
                **describe(gps[positions]),
            }
        )
    protocol = SimpleNamespace(
        cohorts=[(cohort, [day])],
        cohort_for=lambda _: cohort,
        routes=routes,
        seeds=seeds,
        min_training_n=_CACHE["min_n"],
        model_mode="post_route_fit",
    )
    inputs = SimpleNamespace(networks={day: net})
    for variant in VARIANTS:
        predictions = np.empty((len(seeds), len(observed)), dtype=float)
        if variant in {"schedule", "ar", "empirical"}:
            frames = iter_baseline(_CACHE["fitted"], variant, inputs, protocol)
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
        for i, (seed, frame) in enumerate(zip(seeds, frames, strict=True)):
            _write_progress(
                output,
                day,
                status="running",
                variant=variant,
                completed_seeds=i,
                planned_seeds=len(seeds),
            )
            if frame.duplicated(KEY).any():
                raise ValueError("powtórzone prognozy")
            values = frame.set_index(KEY).arr_delay_s.reindex(keys).to_numpy(float)
            if not np.isfinite(values).all():
                raise ValueError("niekompletne prognozy")
            predictions[i] = values
            error = values - gps
            for route, positions in groups.items():
                stats = describe(values[positions])
                replications.append(
                    {
                        "route_id": route,
                        "variant": variant,
                        "replication": seed,
                        "n_arrivals": len(positions),
                        **stats,
                    }
                )
                if route != "__all__":
                    checks.append(
                        {
                            "service_date": day,
                            "route_id": route,
                            "variant": variant,
                            "replication": seed,
                            "n": len(positions),
                            "mae_s": float(np.abs(error[positions]).mean()),
                            "rmse_s": float(np.sqrt(np.mean(error[positions] ** 2))),
                            "bias_s": float(error[positions].mean()),
                        }
                    )
        mean = predictions.mean(axis=0)
        error = mean - gps
        for route, positions in groups.items():
            for label, values in [
                ("mean_forecast", mean[positions]),
                ("predictive", predictions[:, positions].reshape(-1)),
            ]:
                distributions.append(
                    {
                        "route_id": route,
                        "variant": variant,
                        "representation": label,
                        "n_arrivals": len(positions),
                        **describe(values),
                    }
                )
            if route != "__all__":
                checks.append(
                    {
                        "service_date": day,
                        "route_id": route,
                        "variant": variant,
                        "replication": -1,
                        "n": len(positions),
                        "mae_s": float(np.abs(error[positions]).mean()),
                        "rmse_s": float(np.sqrt(np.mean(error[positions] ** 2))),
                        "bias_s": float(error[positions].mean()),
                    }
                )
        _write_progress(
            output,
            day,
            status="running",
            variant=variant,
            completed_seeds=len(seeds),
            planned_seeds=len(seeds),
        )
    checks = pd.DataFrame(checks)
    expected = pd.concat(
        [reference, mean_reference.assign(replication=-1)], ignore_index=True
    )
    identity = ["service_date", "route_id", "variant", "replication"]
    actual_keys = pd.MultiIndex.from_frame(checks[identity])
    expected_keys = pd.MultiIndex.from_frame(expected[identity])
    if (
        actual_keys.has_duplicates
        or expected_keys.has_duplicates
        or not actual_keys.sort_values().equals(expected_keys.sort_values())
    ):
        raise ValueError("różne klucze oceny względem TEST")
    measured = checks.set_index(identity).sort_index()
    expected = expected.set_index(identity).sort_index()
    verified_error = verify_errors(measured, expected)
    write_partition(
        output,
        day,
        {
            "distributions.parquet": pd.DataFrame(distributions).assign(
                day=day, cohort=cohort
            ),
            "replications.parquet": pd.DataFrame(replications).assign(
                day=day, cohort=cohort
            ),
            "coverage.parquet": pd.DataFrame(
                {
                    "route_id": routes,
                    "n_gps": [
                        int(observed.route_id.eq(route).sum()) for route in routes
                    ],
                }
            ),
            "reproduction.parquet": pd.DataFrame(
                [
                    {
                        "max_error_s": verified_error,
                        "n_arrivals": len(observed),
                        "n_models": len(VARIANTS),
                        "n_seeds": len(seeds),
                    }
                ]
            ),
        },
    )
    _write_progress(
        output,
        day,
        status="complete",
        max_reproduction_error_s=verified_error,
        n_arrivals=len(observed),
        peak_rss_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024**3,
    )
    return day


def run(root, output, jobs):
    """Wykonuje osiem niezależnych dób przy zamrożonych źródłach i modelach."""
    frozen_path = root / "selected-model"
    record = verify_snapshot(frozen_path)
    decision_path = ROOT / "configs/final/v1/selected-model.yaml"
    decision = yaml.safe_load(decision_path.read_text())
    if (
        sha256(frozen_path / "snapshot.json")
        != decision["selected_model_snapshot_sha256"]
    ):
        raise ValueError("zmieniony model SELECT")
    selection = json.loads((frozen_path / "selection-run.json").read_text())["identity"]
    cohorts = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]
    dates = validate_decision(decision, record["metadata"], selection, cohorts)
    verify_snapshot(frozen_path / "models")
    verify_snapshot(root / "baselines")
    sources = source_lineage(root, selection)
    for folder, expected in [
        (root / "raw-inputs", sources["raw"]),
        (root / "cohort-inputs", sources["cohorts"]),
        (root / "baselines", selection["baselines"]),
        (frozen_path / "models", decision["registry_sha256"]),
    ]:
        if sha256(folder / "snapshot.json") != expected:
            raise ValueError("zmienione źródło " + str(folder))
    reference = json.loads((root / "comparison-test/run.json").read_text())["identity"]
    if (
        reference["model_selection_sha256"] != sha256(frozen_path / "snapshot.json")
        or reference["days"] != dates
        or reference["seeds"] != decision["seeds"]
    ):
        raise ValueError("inna referencyjna ocena TEST")
    for name, digest in reference["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("zmieniony kod oceny: " + name)
    identity = {
        "days": dates,
        "seeds": decision["seeds"],
        "variants": list(VARIANTS),
        "reference_run_sha256": sha256(root / "comparison-test/run.json"),
        "model_selection_sha256": sha256(frozen_path / "snapshot.json"),
        "raw": sources["raw"],
        "cohorts": sources["cohorts"],
        "baselines": selection["baselines"],
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/calibration/run_final_selection.py",
                "tools/calibration/run_final_test.py",
                str(Path(__file__).resolve().relative_to(ROOT)),
            ),
        ),
        "uv_lock": sha256(ROOT / "uv.lock"),
        "distribution_definition": "event_replication_equal_weight_mixture;mean_forecast_separate",
        "thresholds_s": {
            "early": 0,
            "early_over1min": -60,
            "late_over5min": 300,
            "late_over10min": 600,
        },
        "threshold_rule": "strict",
        "libraries": {"numpy": np.__version__, "pandas": pd.__version__},
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            (
                "seeds",
                "variants",
                "baselines",
                "model_selection_sha256",
                "distribution_definition",
                "threshold_rule",
                "thresholds_s",
                "uv_lock",
                "libraries",
            ),
        )
        pending = [day for day in dates if not completed_partition(output, day)]
        if pending:
            verify_snapshot(root / "raw-inputs")

        def progress(status):
            atomic_write_bytes(
                output / "progress.json",
                (
                    json.dumps(
                        {
                            "status": status,
                            "completed_days": sum(
                                completed_partition(output, day) for day in dates
                            ),
                            "planned_days": len(dates),
                            "workers": jobs,
                        },
                        indent=2,
                    )
                    + "\n"
                ).encode(),
            )

        progress("running")
        if jobs == 1:
            if pending:
                _init_worker(str(root))
            for day in pending:
                evaluate_day(root, output, day, dates[day], decision["seeds"])
                progress("running")
        elif pending:
            with ProcessPoolExecutor(
                max_workers=jobs, initializer=_init_worker, initargs=(str(root),)
            ) as pool:
                futures = {
                    pool.submit(
                        evaluate_day,
                        str(root),
                        str(output),
                        day,
                        dates[day],
                        decision["seeds"],
                    ): day
                    for day in pending
                }
                try:
                    for future in as_completed(futures):
                        day = future.result()
                        logger.info("Ukończono rozkłady %s", day)
                        progress("running")
                except BaseException:
                    for future in futures:
                        future.cancel()
                    progress("failed")
                    raise
        progress("complete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--jobs", type=int, choices=[1, 2], default=2)
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.out or args.root / "comparison-distributions-test-v2",
        args.jobs,
    )
