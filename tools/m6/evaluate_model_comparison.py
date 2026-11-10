"""Porównuje modele przyjazdów na wspólnych obserwacjach pięciu zamrożonych dób."""

import argparse
import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
from evaluate_shared_ablation import CONFIG, _arrival_support, _read_day

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.ablations import transform_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.baselines import fit_baselines, predict_baseline
from krakbus.validation.inputs import _observation


def _training(snapshot, days):
    plan = pd.read_parquet(snapshot / "plan.parquet").sort_values(KEY)
    plan = plan.loc[plan.service_date.isin(days)].copy()
    groups = plan.groupby(KEY[:2], sort=False)
    plan["next_sequence"] = groups.stop_sequence.shift(-1)
    plan["to_stop"] = groups.stop_id.shift(-1)
    return pd.concat(
        [
            _observation(
                pd.read_parquet(snapshot / f"raw/events/{day}.parquet"),
                plan.loc[plan.service_date.eq(day)],
            )
            for day in days
        ],
        ignore_index=True,
    )


def _des(net, routes, registry, seeds, rows, variants):
    cfg, _ = registry.resolve(routes)
    model = replace(cfg.model, min_travel_s=1.0)
    selected = select_trips(net, None)
    for seed in seeds:
        noise = draw_noise(net, model, seed)
        starts = chronological_boundary(net, selected, noise, model, None)
        for variant in variants:
            current = transform_noise(noise, "no_u") if variant == "no_u" else noise
            delay = run_chronological(net, selected, current, model, starts)
            yield variant, seed, delay[rows]


def _score(arrivals, variant, seed, prediction):
    if not np.isfinite(prediction).all():
        raise ValueError(f"Niekompletna prognoza {variant}/{seed}")
    actual = arrivals.arr_delay_s.to_numpy()
    metrics = pd.DataFrame(
        {
            "route": arrivals.route_id,
            "abs_error": np.abs(prediction - actual),
            "sq_error": (prediction - actual) ** 2,
            "abs_delay": np.abs(prediction),
        }
    )
    grouped = metrics.groupby("route", sort=True)
    line = grouped.agg(
        n=("abs_error", "size"),
        mae_s=("abs_error", "mean"),
        mse_s2=("sq_error", "mean"),
    ).assign(p90_s=grouped.abs_delay.quantile(0.9))
    line.loc["__city__"] = (
        len(metrics),
        metrics.abs_error.mean(),
        metrics.sq_error.mean(),
        metrics.abs_delay.quantile(0.9),
    )
    return line.reset_index().assign(variant=variant, seed=seed)


def _evaluate(day, source, args, fitted, settings, base, expanded):
    net, _, observed = _read_day(args.static, args.m6, day, source)
    routes = sorted(net.trips.route_id.unique())
    arrivals = _arrival_support(net, observed)
    if arrivals.empty or arrivals.stop_row.isna().any():
        raise ValueError(f"Brak wspólnej próby {day}")
    arrivals["route_id"] = arrivals.trip_id.map(net.trips.route_id)
    rows = arrivals.stop_row.to_numpy(int)
    scores = [
        _score(arrivals, "gps", -1, arrivals.arr_delay_s.to_numpy()),
        _score(arrivals, "schedule", -1, np.zeros(len(arrivals))),
    ]
    for registry, variants in ((base, ("base",)), (expanded, ("full", "no_u"))):
        for variant, seed, delay in _des(
            net, routes, registry, settings.seeds, rows, variants
        ):
            scores.append(_score(arrivals, variant, seed, delay))
    protocol = SimpleNamespace(
        **vars(settings),
        routes=routes,
        cohorts=(("held_out", (day,)),),
        model_mode="post_route_fit",
        cohort_for=lambda _: "held_out",
    )
    inputs = SimpleNamespace(networks={day: net})
    for variant in ("ar", "empirical"):
        forecast = predict_baseline(fitted, variant, inputs, protocol)
        for seed, frame in forecast.groupby("replication", sort=True):
            values = arrivals[KEY[1:]].merge(
                frame[KEY[1:] + ["arr_delay_s"]],
                on=KEY[1:],
                how="left",
                validate="many_to_one",
            )
            scores.append(
                _score(arrivals, variant, int(seed), values.arr_delay_s.to_numpy())
            )
    return pd.concat(scores, ignore_index=True).assign(day=day)


def main():
    """Sprawdza pochodzenie wejść i zapisuje kompletne partycje wyników według dób."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("static", "m6", "out"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    evaluation_path = CONFIG / "city-evaluation.json"
    training_path = CONFIG / "city.json"
    evaluation = json.loads(evaluation_path.read_text())
    training = json.loads(training_path.read_text())
    coverage = json.loads(Path("docs/benchmarks/m6-coverage.json").read_text())
    snapshot = Path(training["training_snapshot"])
    base = Path(training["registry"])
    expanded = args.m6 / "scaleout-remaining-v1/registry"
    sources = (
        (snapshot, training["training_snapshot_sha256"]),
        (base, evaluation["baseline_sha256"]),
        (expanded, coverage["registry_sha256"]),
    )
    for path, checksum in sources:
        verify_snapshot(path)
        if sha256(path / "snapshot.json") != checksum:
            raise ValueError(f"Zmieniona migawka {path}")
    days = training["training_days"]
    if set(days) & set(evaluation["held_out"]):
        raise ValueError("Doby treningowe i walidacyjne muszą być rozłączne")
    settings = SimpleNamespace(
        calibration_days=days, seeds=evaluation["seeds"], min_training_n=30
    )
    open_run(
        args.out,
        {
            "evaluation": sha256(evaluation_path),
            "training": sha256(training_path),
            "registry": coverage["registry_sha256"],
            "min_training_n": settings.min_training_n,
            "script": sha256(Path(__file__)),
        },
        resume=True,
    )
    base_registry = ModelRegistry.load(base)
    registry = ModelRegistry.load(expanded)
    fitted = fit_baselines(
        _training(snapshot, days),
        registry.assignments,
        SimpleNamespace(**vars(settings), model_mode="post_route_fit"),
    )
    for day, source in evaluation["held_out"].items():
        if not completed_partition(args.out, day):
            scores = _evaluate(
                day, source, args, fitted, settings, base_registry, registry
            )
            write_partition(args.out, day, {"scores.parquet": scores})
            print(f"{day}: {len(scores)} wyników model-linia-ziarno", flush=True)


if __name__ == "__main__":
    main()
