"""Sprawdza stabilność średniej prognozy i ogonów na 1000 dodatkowych seedów CALIB."""

import argparse
import importlib.util
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.validation.inputs import _observation

logger = logging.getLogger(__name__)
HELPER = "tools/network_experiments/tail_301_fast.py"
spec = importlib.util.spec_from_file_location("final_mc_projection", ROOT / HELPER)
projection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(projection)


def observation_rows(net, observed):
    """Mapuje GPS na fizyczną kolejność tablic sieci, niezależnie od sortowania planu."""
    keys = ["service_date", "trip_id", "stop_sequence"]
    index = pd.MultiIndex.from_frame(
        net.stop_times.assign(service_date=net.service_date)[keys]
    )
    return index.get_indexer(pd.MultiIndex.from_frame(observed[keys]))


def stability(observed, total, n, reference):
    """Mierzy różnicę średnich względem referencji 1000 seedów, bez usuwania skrajności."""
    predicted = total / n
    rows = []
    for route, indices in observed.groupby("route_id").indices.items():
        error = predicted[indices] - observed.arr_delay_s.to_numpy()[indices]
        mc = np.abs(predicted[indices] - reference[indices])
        rows.append(
            {
                "route_id": route,
                "n_arrivals": len(indices),
                "prediction_rmse_s": float(np.sqrt(np.mean(error**2))),
                "mc_mae_s": float(mc.mean()),
                "mc_p95_s": float(np.quantile(mc, 0.95)),
                "mc_max_s": float(mc.max()),
            }
        )
    return pd.DataFrame(rows)


def tails(net, projected, delay, eta, observed, obs_rows, routes):
    """Zlicza skrajne szumy, czasy jazdy i opóźnienia na wspólnym wsparciu GPS."""
    plan_route = net.stop_times.trip_id.map(net.trips.route_id).astype(str).to_numpy()
    small_route = (
        projected.stop_times.trip_id.map(projected.trips.route_id)
        .astype(str)
        .to_numpy()
    )
    outgoing = net.stop_times.seg_id.ge(0).to_numpy()
    small_outgoing = projected.stop_times.seg_id.ge(0).to_numpy()
    rows = []
    for route in routes:
        positions = np.flatnonzero((plan_route == route) & outgoing)
        noise = eta[(small_route == route) & small_outgoing]
        travel = (
            net.stop_times.t_s.to_numpy()[positions]
            + delay[positions + 1]
            - delay[positions]
        )
        common = observed.route_id.eq(route).to_numpy()
        values = delay[obs_rows[common]]
        rows.append(
            {
                "route_id": route,
                "n_segments": len(positions),
                "eta_gt_1h": int((noise > 3600).sum()),
                "eta_lt_minus1h": int((noise < -3600).sum()),
                "max_eta_s": float(noise.max()) if len(noise) else np.nan,
                "travel_gt_1h": int((travel > 3600).sum()),
                "max_travel_s": float(travel.max()) if len(travel) else np.nan,
                "minimum_travel_hits": int(
                    np.isclose(travel, 1, atol=1e-6, rtol=0).sum()
                ),
                "n_arrivals": len(values),
                "arrival_gt_1h": int((values > 3600).sum()),
                "max_arrival_delay_s": float(values.max()) if len(values) else np.nan,
                "p90_abs_delay_s": float(np.quantile(np.abs(values), 0.9))
                if len(values)
                else np.nan,
            }
        )
    return pd.DataFrame(rows)


def run(root, output):
    """Zapisuje co 10 seedów niezmienne sumy prognoz i statystyki wszystkich losowań."""
    selected = root / "selected-model"
    decision = yaml.safe_load(
        (ROOT / "configs/final/v1/selected-model.yaml").read_text()
    )
    meta = verify_snapshot(selected)
    if (
        sha256(selected / "snapshot.json") != decision["selected_model_snapshot_sha256"]
        or {k: v for k, v in decision.items() if k != "selected_model_snapshot_sha256"}
        != meta["metadata"]
    ):
        raise ValueError("zmieniony wybór modelu")
    registry_path = selected / "models"
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != decision["registry_sha256"]:
        raise ValueError("zmieniony rejestr")
    registry = ModelRegistry.load(registry_path)
    selection = json.loads((selected / "selection-run.json").read_text())["identity"]
    for name, digest in selection["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("zmieniony kod modelu: " + name)
    training = root / "training"
    train = verify_snapshot(training)
    cohort = verify_snapshot(root / "cohort-inputs")
    calib = cohort["metadata"]["cohorts"]["calib"]
    if (
        train["metadata"]["split"]["calib"] != calib
        or sha256(root / "cohort-inputs/snapshot.json") != selection["cohorts"]
    ):
        raise ValueError("niezgodny CALIB")
    days = [
        min(day for day in calib if pd.Timestamp(day).dayofweek == weekday)
        for weekday in (0, 5, 6)
    ]
    verify_snapshot(root / "route-plan")
    coverage = pd.read_parquet(root / "route-plan/coverage.parquet")
    fallback = (
        coverage.loc[coverage.status.eq("low_n") & coverage.observed_days.ge(3)]
        .sort_values(["n_good", "route_id"], ascending=[False, True])
        .iloc[0]
        .route_id
    )
    routes = [
        "124",
        "144",
        "169",
        "173",
        "174",
        "179",
        "195",
        "301",
        "610",
        str(fallback),
    ]
    extra_seeds = list(range(71001, 72001))
    if set(extra_seeds) & set(decision["seeds"]):
        raise ValueError("powtórzone seedy referencji i rozszerzenia")
    identity = {
        "days": days,
        "routes": routes,
        "selection_rule": "six_corridor_plus_195_301_610_and_largest_low_n_CALIB_at_least_3_days;first_CALIB_Mon_Sat_Sun",
        "original_seeds": decision["seeds"],
        "additional_seeds": extra_seeds,
        "milestones": [30, 100, 300, 1000],
        "model": sha256(selected / "snapshot.json"),
        "training": sha256(training / "snapshot.json"),
        "cohorts": selection["cohorts"],
        "route_plan": sha256(root / "route-plan/snapshot.json"),
        "runtime": runtime_fingerprint(
            ROOT, extra_files=(HELPER, str(Path(__file__).resolve().relative_to(ROOT)))
        ),
        "boundary": "full_blocks_zero_roots",
        "scope": "conditional_MC_diagnostic_no_model_selection",
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        total_runs = len(days) * (len(extra_seeds) + len(decision["seeds"]))
        completed_runs = 0
        for day in days:
            net = load_network(training, day)
            cfg, _ = registry.resolve(sorted(net.trips.route_id.astype(str).unique()))
            model = cfg.model
            if (
                not model.not_before_schedule
                or model.min_travel_s != 1
                or model.gamma != 0
            ):
                raise ValueError("niezgodna reguła modelu")
            blocks = net.trips.loc[
                net.trips.route_id.astype(str).isin(routes), "block_key"
            ]
            chosen = np.flatnonzero(net.trips.block_key.isin(blocks))
            projected, positions = projection.project_blocks(net, chosen)
            observed = _observation(
                pd.read_parquet(root / f"cohort-inputs/events/{day}.parquet"),
                plan_frame(net),
            )
            observed = observed.loc[
                observed.route_id.astype(str).isin(routes)
                & np.isfinite(observed.arr_delay_s)
            ].reset_index(drop=True)
            obs_rows = observation_rows(net, observed)
            if (obs_rows < 0).any() or observed.empty:
                raise ValueError("niekompletne wsparcie CALIB")
            prepared = day + "-inputs"
            if not completed_partition(output, prepared):
                write_partition(
                    output,
                    prepared,
                    {
                        "observed.parquet": observed,
                        "coverage.parquet": pd.DataFrame(
                            {
                                "route_id": routes,
                                "n_gps": [
                                    int(observed.route_id.eq(r).sum()) for r in routes
                                ],
                                "n_planned_trips": [
                                    int(net.trips.route_id.eq(r).sum()) for r in routes
                                ],
                            }
                        ),
                    },
                )
            for stage, seeds in [
                ("original", identity["original_seeds"]),
                ("extra", extra_seeds),
            ]:
                accumulated = np.zeros(len(observed))
                for batch in range(0, len(seeds), 10):
                    key = f"{day}-{stage}-{batch // 10:03d}"
                    own = seeds[batch : batch + 10]
                    if completed_partition(output, key):
                        accumulated = pd.read_parquet(
                            output / "partitions" / key / "accum.parquet"
                        ).sum_s.to_numpy(float)
                        completed_runs += len(own)
                        continue
                    rows = []
                    for seed in own:
                        actual_seed = CalibrationContext.day_seed(seed, day)
                        delay, eta = projection.projected_forecast(
                            net, projected, positions, model, actual_seed
                        )
                        if seed == seeds[0]:
                            canonical = draw_noise(net, model, actual_seed)
                            all_trips = np.arange(len(net.trips))
                            boundary = chronological_boundary(
                                net, all_trips, canonical, model, None
                            )
                            full = run_chronological(
                                net, all_trips, canonical, model, boundary
                            )
                            np.testing.assert_allclose(
                                delay[positions], full[positions], atol=1e-6, rtol=0
                            )
                        if not np.isfinite(delay[obs_rows]).all():
                            raise ValueError("niekompletna prognoza")
                        accumulated += delay[obs_rows]
                        rows.append(
                            tails(
                                net, projected, delay, eta, observed, obs_rows, routes
                            ).assign(seed=seed, stage=stage, day=day)
                        )
                    write_partition(
                        output,
                        key,
                        {
                            "tails.parquet": pd.concat(rows, ignore_index=True),
                            "accum.parquet": pd.DataFrame({"sum_s": accumulated}),
                        },
                    )
                    completed_runs += len(own)
                    atomic_write_bytes(
                        output / "progress.json",
                        (
                            json.dumps(
                                {
                                    "status": "running",
                                    "day": day,
                                    "stage": stage,
                                    "completed_runs": completed_runs,
                                    "planned_runs": total_runs,
                                },
                                indent=2,
                            )
                            + "\n"
                        ).encode(),
                    )
                    logger.info(
                        "%s %s %s/%s: całość %s/%s",
                        day,
                        stage,
                        batch + len(own),
                        len(seeds),
                        completed_runs,
                        total_runs,
                    )
            final = (
                pd.read_parquet(
                    output / "partitions" / f"{day}-extra-099/accum.parquet"
                ).sum_s.to_numpy(float)
                / 1000
            )
            cases = [("original30", 30, f"{day}-original-002")]
            cases += [
                (f"extra{n}", n, f"{day}-extra-{n // 10 - 1:03d}")
                for n in identity["milestones"]
            ]
            comparisons = []
            for label, n, key in cases:
                values = pd.read_parquet(
                    output / "partitions" / key / "accum.parquet"
                ).sum_s.to_numpy(float)
                comparisons.append(
                    stability(observed, values, n, final).assign(
                        day=day, estimate=label, replications=n
                    )
                )
            if not completed_partition(output, day + "-stability"):
                write_partition(
                    output,
                    day + "-stability",
                    {"stability.parquet": pd.concat(comparisons, ignore_index=True)},
                )
        atomic_write_bytes(
            output / "progress.json",
            (
                json.dumps(
                    {
                        "status": "complete",
                        "completed_runs": completed_runs,
                        "planned_runs": total_runs,
                    },
                    indent=2,
                )
                + "\n"
            ).encode(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(args.root.resolve(), args.out or args.root / "diagnostics-mc")
