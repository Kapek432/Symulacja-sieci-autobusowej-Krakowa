"""Ponawia sześć lokalizacji zakłóceń na zamrożonym modelu i pięciu dobach TEST."""

import argparse
import importlib.util
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from extended_test_inputs import (
    build_network,
    evaluation_index,
    reuse_prior_days,
    source_lineage,
)

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.fast import run_fast
from krakbus.sim.model import base_increments
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)

logger = logging.getLogger(__name__)
HELPER = "tools/network_experiments/city_disruptions.py"
spec = importlib.util.spec_from_file_location("final_disruption_metrics", ROOT / HELPER)
metrics = importlib.util.module_from_spec(spec)
spec.loader.exec_module(metrics)
DOSES = [120, 300, 600]


def prepare_cases(net, locations, doses):
    """Wyznacza ekspozycję na podstawie planu danej doby, przed symulacją efektów."""
    cases = []
    for loc in locations:
        shock = SegmentShock(loc["from_stop"], loc["to_stop"], 59400, 61200, doses[0])
        exposure = shock_exposure(net, (shock,))
        if exposure.empty:
            raise ValueError(f"brak ekspozycji {loc['id']} w {net.service_date}")
        direct = exposure.trip_id.unique()
        reached = descendants(net.trips, direct)
        keys = ["trip_id", "stop_sequence"]
        mask = pd.MultiIndex.from_frame(net.stop_times[keys]).isin(
            pd.MultiIndex.from_frame(exposure[keys])
        )
        for dose in doses:
            cases.append(
                (
                    loc,
                    SegmentShock(loc["from_stop"], loc["to_stop"], 59400, 61200, dose),
                    direct,
                    reached,
                    mask,
                )
            )
    return cases


def run_seed(net, model, cases, seed, *, verify_kernel=False):
    """Porównuje 18 interwencji z jednym wspólnym baseline i losowaniem doby."""
    selected = select_trips(net, None)
    actual_seed = CalibrationContext.day_seed(seed, net.service_date)
    noise = draw_noise(net, model, actual_seed)
    starts = chronological_boundary(net, selected, noise, model, None)
    base = run_chronological(net, selected, noise, model, starts)
    if verify_kernel:
        np.testing.assert_allclose(
            base,
            run_fast(net, selected, noise, model, starts),
            atol=metrics.TOL,
            rtol=0,
        )
    increments = base_increments(net, noise, model)
    arr = net.stop_times.arr_s.to_numpy(float)
    rows = []
    for loc, shock, direct, reached, exposure in cases:
        shifted = apply_shocks(noise, net, model, (shock,))
        np.testing.assert_allclose(
            base_increments(net, shifted, model) - increments,
            shock.delay_s * exposure,
            atol=metrics.TOL,
            rtol=0,
        )
        changed = run_chronological(net, selected, shifted, model, starts)
        rows.append(
            {
                "day": net.service_date,
                "id": loc["id"],
                "dose_s": shock.delay_s,
                "seed": seed,
                "day_seed": actual_seed,
                "exposed_trips": len(direct),
                **metrics.measure(net, arr, base, changed, direct, reached),
            }
        )
    return rows


def run(root, decision_path, output):
    """Wznawia wyłącznie zgodny protokół; wyniki zapisuje osobno dla doby i seeda."""
    frozen = root / "selected-model"
    record = verify_snapshot(frozen)
    decision = yaml.safe_load(decision_path.read_text())
    if sha256(frozen / "snapshot.json") != decision["selected_model_snapshot_sha256"]:
        raise ValueError("inna migawka wyboru SELECT")
    if {
        k: v for k, v in decision.items() if k != "selected_model_snapshot_sha256"
    } != record["metadata"]:
        raise ValueError("zmieniona decyzja SELECT")
    if decision["chosen_des_variant"] != "m3":
        raise ValueError("adapter wymaga wybranego pełnego DES")
    registry_path = frozen / "models"
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != decision["registry_sha256"]:
        raise ValueError("inny rejestr modeli")
    cohort = root / "cohort-inputs"
    cohorts = verify_snapshot(cohort)["metadata"]["cohorts"]
    raw = root / "raw-inputs"
    selection = json.loads((frozen / "selection-run.json").read_text())["identity"]
    sources = source_lineage(root, selection)
    for name, checksum in selection["runtime"].items():
        if sha256(ROOT / name) != checksum:
            raise ValueError("zmieniony kod względem SELECT: " + name)
    source = ROOT / "configs/experiments/scheduled-start-v2/disruptions.json"
    historical = json.loads(source.read_text())
    locations = [
        {
            key: loc[key]
            for key in ("id", "from_stop", "to_stop", "from_name", "to_name")
        }
        for loc in historical["locations"]
    ]
    identity = {
        "days": cohorts["test"],
        "seeds": decision["seeds"],
        "doses_s": DOSES,
        "locations": locations,
        "window_s": [59400, 61200],
        "threshold_s": 60,
        "model": sha256(frozen / "snapshot.json"),
        "raw": sources["raw"],
        "cohorts": sources["cohorts"],
        "source_protocol": sha256(source),
        "runtime": runtime_fingerprint(
            ROOT, extra_files=(HELPER, str(Path(__file__).resolve().relative_to(ROOT)))
        ),
        "boundary": "zero",
        "day_seed": "CalibrationContext.day_seed",
        "interpretation": "paired_model_interventions_ordinary_test_days",
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            (
                "seeds",
                "model",
                "doses_s",
                "locations",
                "window_s",
                "threshold_s",
                "source_protocol",
            ),
        )
        verify_snapshot(raw)
        registry = ModelRegistry.load(registry_path)
        index = evaluation_index(root)
        total = len(identity["days"]) * len(identity["seeds"])
        done = sum(
            completed_partition(output, f"{day}-s{seed}")
            for day in identity["days"]
            for seed in identity["seeds"]
        )

        def progress(status, **extra):
            atomic_write_bytes(
                output / "progress.json",
                (
                    json.dumps(
                        {
                            "status": status,
                            "completed_pairs": done,
                            "planned_pairs": total,
                            "scenarios_per_pair": 18,
                            **extra,
                        },
                        indent=2,
                    )
                    + "\n"
                ).encode(),
            )

        for day in identity["days"]:
            pending = [
                seed
                for seed in identity["seeds"]
                if not completed_partition(output, f"{day}-s{seed}")
            ]
            if not pending:
                continue
            net = build_network(index, day, "Europe/Warsaw")
            cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
            model = cfg.model
            if (
                not model.not_before_schedule
                or model.min_travel_s != 1
                or model.gamma != 0
            ):
                raise ValueError("niezgodna reguła modelu końcowego")
            cases = prepare_cases(net, locations, DOSES)
            for seed in pending:
                progress("running", day=day, seed=seed)
                rows = run_seed(
                    net, model, cases, seed, verify_kernel=seed == pending[0]
                )
                write_partition(
                    output, f"{day}-s{seed}", {"pairs.parquet": pd.DataFrame(rows)}
                )
                done += 1
                progress("running", day=day, seed=seed)
                logger.info("%s seed %s: %s/%s par", day, seed, done, total)
        if not completed_partition(output, "summary"):
            pairs = pd.concat(
                [
                    pd.read_parquet(
                        output / "partitions" / f"{day}-s{seed}" / "pairs.parquet"
                    )
                    for day in identity["days"]
                    for seed in identity["seeds"]
                ],
                ignore_index=True,
            )
            daily = (
                pairs.groupby(["day", "id", "dose_s"], as_index=False)
                .mean(numeric_only=True)
                .drop(columns=["seed", "day_seed"])
            )
            overall = daily.groupby(["id", "dose_s"], as_index=False).mean(
                numeric_only=True
            )
            write_partition(
                output,
                "summary",
                {
                    "pairs.parquet": pairs,
                    "daily.parquet": daily,
                    "overall.parquet": overall,
                },
            )
        progress(
            "complete",
            summary_sha256=sha256(output / "partitions/summary/snapshot.json"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.decision.resolve(),
        args.out or args.root / "scenario-disruptions",
    )
