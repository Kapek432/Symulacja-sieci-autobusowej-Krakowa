"""Porównuje małe dodatnie sprzężenie DES z GPS na zwykłych dobach TEST."""

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from analyze_gps_headways import (
    adjacent_pairs,
    prepare_headways,
    summarize_persistence,
    verified_test_inputs,
)

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.sim.boundary import boundary_starts
from krakbus.sim.chronological_interactions import (
    InteractionDomainError,
    run_chronological_interactions,
)
from krakbus.sim.fast import run_fast
from krakbus.sim.model import base_increments
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

GAMMAS = (0.0, 0.001, 0.01)


def headway_metrics(plan, cohort, vehicle, fraction):
    """Sumuje porównywalne pary dla całej sieci i osobno dla linii 179."""
    pairs = adjacent_pairs(cohort, "actual_s", vehicle, fraction)
    persistence = summarize_persistence(plan, cohort, pairs.loc[pairs.short])
    totals = []
    for panel in ("network", "179"):
        pool = pairs if panel == "network" else pairs.loc[pairs.route_id.eq(panel)]
        counts = (
            persistence
            if panel == "network"
            else persistence.loc[persistence.index == panel]
        )
        totals.append(
            {"panel": panel, "pairs": len(pool)}
            | {key: int(value) for key, value in counts.sum().items()}
        )
    return totals


def run_day(net, observations_path, model, seeds, settings):
    """Wykonuje sparowane realizacje, zwraca liczniki odstępów i dobowy RMSE."""
    day = net.service_date
    print(f"Porównanie GPS i DES: {day}", file=sys.stderr, flush=True)
    plan, observed, cohort = prepare_headways(
        net, pd.read_parquet(observations_path), settings
    )
    complete = cohort.loc[cohort.complete]
    fraction = settings["bunching_fraction"]
    rows = [
        dict(row, source="gps", gamma=None, seed=None, status="complete")
        for row in headway_metrics(plan, complete, "vehicle_id", fraction)
    ]
    positions = net.stop_times.assign(service_date=day).set_index(KEY).index
    arrival_obs = observed.loc[observed.arr_delay_s.notna()].set_index(KEY)
    observed_rows = positions.get_indexer(arrival_obs.index)
    if (observed_rows < 0).any():
        raise ValueError("Przyjazdy GPS poza rozkładem")
    actual_delays = arrival_obs.arr_delay_s.to_numpy(float)
    cohort_rows = positions.get_indexer(complete.set_index(KEY).index)
    if (cohort_rows < 0).any():
        raise ValueError("Grupy GPS poza rozkładem")
    sums = {gamma: np.zeros(len(actual_delays)) for gamma in GAMMAS}
    runs = dict.fromkeys(GAMMAS, 0)
    selected = select_trips(net, None)
    base_arrivals = net.stop_times.arr_s.to_numpy(float)
    for seed in seeds:
        noise = draw_noise(net, model, CalibrationContext.day_seed(seed, day))
        starts = boundary_starts(net, selected, noise, model, None)
        increments = base_increments(net, noise, model)
        reference = run_fast(net, selected, noise, model, starts)
        if seed == seeds[0]:
            check = run_chronological_interactions(
                net, selected, increments, noise.delta, model, starts, "route"
            )
            np.testing.assert_allclose(
                check.arrival_delay, reference, atol=1e-6, rtol=0
            )
        for gamma in GAMMAS:
            labels = {"source": "des", "gamma": gamma, "seed": seed}
            try:
                if gamma == 0:
                    delays = reference
                    if delays.max() > settings["max_delay_s"]:
                        raise InteractionDomainError(delays.max())
                else:
                    delays = run_chronological_interactions(
                        net,
                        selected,
                        increments,
                        noise.delta,
                        replace(model, gamma=gamma),
                        starts,
                        "route",
                        max_delay_s=settings["max_delay_s"],
                    ).arrival_delay
            except InteractionDomainError as exc:
                rows.append(
                    labels | {"status": "outside_model_domain", "delay_s": exc.delay_s}
                )
                continue
            if not np.isfinite(delays).all():
                raise ValueError("Brak skończonej prognozy")
            sums[gamma] += delays[observed_rows]
            runs[gamma] += 1
            simulated = complete.assign(
                actual_s=base_arrivals[cohort_rows] + delays[cohort_rows]
            )
            rows.extend(
                labels | row | {"status": "complete"}
                for row in headway_metrics(plan, simulated, "block_key", fraction)
            )
    errors = []
    for gamma, count in runs.items():
        rmse = (
            np.sqrt(np.mean((sums[gamma] / count - actual_delays) ** 2))
            if count == len(seeds)
            else np.nan
        )
        errors.append(
            {
                "gamma": gamma,
                "replications": count,
                "arrivals": len(actual_delays),
                "rmse_s": rmse,
            }
        )
    return {
        "headways.parquet": pd.DataFrame(rows).assign(service_date=day),
        "rmse.parquet": pd.DataFrame(errors).assign(service_date=day),
    }


def run(root, output, workers):
    """Wznawia doby z tym samym rejestrem, danymi i ustawieniami porównania."""
    cohorts, sources = verified_test_inputs(root)
    frozen = root / "selected-model"
    decision = verify_snapshot(frozen)["metadata"]
    if (
        sha256(frozen / "snapshot.json") != sources["model_selection_sha256"]
        or decision["chosen_des_variant"] != "m3"
    ):
        raise ValueError("Inny model niż w końcowej ocenie")
    registry = ModelRegistry.load(frozen / "models")
    days = cohorts["metadata"]["cohorts"]["test"]
    seeds = sources["seeds"][:10]
    settings = yaml.safe_load((ROOT / "configs/config.yaml").read_text())["scenarios"][
        "bunching"
    ]
    identity = {
        "days": days,
        "seeds": seeds,
        "gammas": GAMMAS,
        "settings": settings,
        "test_sha256": sha256(root / "comparison-test/run.json"),
        "entrypoint": sha256(Path(__file__)),
        "headways": sha256(Path(__file__).with_name("analyze_gps_headways.py")),
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        pending = [day for day in days if not completed_partition(output, day)]
        if not pending:
            return
        index = index_schedule(load_schedule(root / "raw-inputs/static"))
        with ProcessPoolExecutor(max_workers=workers) as pool:
            jobs = {}
            for day in pending:
                name = f"events/{day}.parquet"
                path = root / "cohort-inputs" / name
                if sha256(path) != cohorts["files"][name]:
                    raise ValueError(f"Zmienione obserwacje dla {day}")
                net = build_network(index, day, "Europe/Warsaw")
                cfg, _ = registry.resolve(
                    sorted(net.trips.route_id.astype(str).unique())
                )
                if cfg.model.gamma != 0:
                    raise ValueError("Rejestr bazowy wymaga gamma=0")
                jobs[pool.submit(run_day, net, path, cfg.model, seeds, settings)] = day
            for job in as_completed(jobs):
                day = jobs[job]
                write_partition(output, day, job.result())
                print(f"Zapisano porównanie: {day}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    run(args.root, args.output, args.workers)
