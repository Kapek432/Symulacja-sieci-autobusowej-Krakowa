"""Porównuje reguły rezerwy na końcowym DES z informacją dostępną o 17:00."""

import argparse
import importlib.util
import json
import logging
import sys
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
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import trip_l_min
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)

logger = logging.getLogger(__name__)
previous_path = sys.path.copy()
try:
    sys.path.insert(0, str(ROOT / "tools/network_experiments"))
    spec = importlib.util.spec_from_file_location(
        "final_reserve_policies", ROOT / "tools/network_experiments/reserve_bus.py"
    )
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
finally:
    sys.path[:] = previous_path
REACTIONS = [2, 5, 10]


def evaluate(net, model, delay, services, seed):
    """Wybiera linię bez przyszłych zdarzeń i dopiero potem ocenia dodatkowy odjazd."""
    trips, st = net.trips, net.stop_times
    first = trips.row_start.to_numpy(int)
    last = first + trips.n_rows.to_numpy(int) - 1
    previous = trips.index.get_indexer(trips.prev_trip)
    minimum = trip_l_min(net, model)
    arr, dep = st.arr_s.to_numpy(float), st.dep_s.to_numpy(float)
    arrivals, departures = arr + delay, dep + delay
    if not np.isfinite(departures).all():
        raise ValueError("nieokreślony przebieg kontroli z incydentem")
    snapshot = {
        route: helper._forecast(
            positions, first, last, previous, arrivals, departures, arr, dep, minimum
        )
        for route, positions in services.items()
    }
    # Pełne przyszłe odjazdy służą wyłącznie ocenie już podjętej decyzji.
    actual = {
        route: np.sort(departures[first[positions]])
        for route, positions in services.items()
    }
    forecasts = [
        {
            "day": net.service_date,
            "seed": seed,
            "route": route,
            **{k: v for k, v in pred.items() if k != "trip"},
            "trip": trips.index[pred["trip"]],
        }
        for route, pred in snapshot.items()
    ]
    rows = []
    for reaction in REACTIONS:
        launch = helper.DECISION + 60 * reaction
        choices = helper._choose(snapshot, launch)
        for policy, route in choices.items():
            position = snapshot[route]["trip"] if route else None
            rows.append(
                {
                    "day": net.service_date,
                    "seed": seed,
                    "reaction_min": reaction,
                    "policy": policy,
                    "route": route,
                    "extra_departures": int(route is not None),
                    "nominal_service_s": float(
                        arr[last[position]] - dep[first[position]]
                    )
                    if route
                    else 0.0,
                    **helper._measure(actual, route, launch),
                }
            )
    return rows, forecasts


def run(root, decision_path, output):
    """Utrwala tożsamość i kompletną siatkę decyzji bez zmiany modelu po TEST."""
    frozen = root / "selected-model"
    record = verify_snapshot(frozen)
    decision = yaml.safe_load(decision_path.read_text())
    if (
        sha256(frozen / "snapshot.json") != decision["selected_model_snapshot_sha256"]
        or {k: v for k, v in decision.items() if k != "selected_model_snapshot_sha256"}
        != record["metadata"]
    ):
        raise ValueError("zmieniony wybór modelu SELECT")
    if decision["chosen_des_variant"] != "m3":
        raise ValueError("adapter wymaga pełnego DES")
    registry_path = frozen / "models"
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != decision["registry_sha256"]:
        raise ValueError("zmieniony rejestr")
    selection = json.loads((frozen / "selection-run.json").read_text())["identity"]
    cohort = root / "cohort-inputs"
    cohorts = verify_snapshot(cohort)["metadata"]["cohorts"]
    raw = root / "raw-inputs"
    sources = source_lineage(root, selection)
    for name, checksum in selection["runtime"].items():
        if sha256(ROOT / name) != checksum:
            raise ValueError("zmieniony kod oceny: " + name)
    source = ROOT / "configs/experiments/scheduled-start-v2/disruptions.json"
    old = json.loads(source.read_text())
    location = next(loc for loc in old["locations"] if loc["id"] == "P1")
    shock = SegmentShock(location["from_stop"], location["to_stop"], 59400, 61200, 300)
    helpers = tuple(
        str(path.relative_to(ROOT))
        for path in (ROOT / "tools/network_experiments").glob("*.py")
    )
    identity = {
        "days": cohorts["test"],
        "seeds": decision["seeds"],
        "reaction_minutes": REACTIONS,
        "policies": list(helper.POLICIES),
        "decision_s": helper.DECISION,
        "evaluation_end_s": helper.END,
        "origin_stop": helper.ORIGIN,
        "services": helper.SERVICES,
        "incident": {
            "from_stop": shock.from_stop,
            "to_stop": shock.to_stop,
            "window_s": [shock.start_s, shock.end_s],
            "dose_s": shock.delay_s,
        },
        "model": sha256(frozen / "snapshot.json"),
        "raw": sources["raw"],
        "cohorts": sources["cohorts"],
        "reference_protocol_sha256": sha256(source),
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=helpers + (str(Path(__file__).resolve().relative_to(ROOT)),),
        ),
        "boundary": "zero",
        "day_seed": "CalibrationContext.day_seed",
        "interpretation": "one_terminal_additional_departure_no_demand_or_vehicle_return",
        "reserve_available_at_decision": True,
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
                "reference_protocol_sha256",
                "policies",
                "reaction_minutes",
                "origin_stop",
                "services",
                "incident",
                "decision_s",
                "evaluation_end_s",
            ),
        )
        verify_snapshot(raw)
        index = evaluation_index(root)
        registry = ModelRegistry.load(registry_path)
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
                            "policies_per_pair": 9,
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
                raise ValueError("niezgodna reguła symulacji")
            direct = shock_exposure(net, (shock,)).trip_id.unique()
            services = helper._services(net, direct)
            selected = select_trips(net, None)
            for seed in pending:
                progress("running", day=day, seed=seed)
                noise = draw_noise(net, model, CalibrationContext.day_seed(seed, day))
                shifted = apply_shocks(noise, net, model, (shock,))
                boundary = chronological_boundary(net, selected, shifted, model, None)
                delay = run_chronological(net, selected, shifted, model, boundary)
                rows, forecasts = evaluate(net, model, delay, services, seed)
                write_partition(
                    output,
                    f"{day}-s{seed}",
                    {
                        "pairs.parquet": pd.DataFrame(rows),
                        "forecasts.parquet": pd.DataFrame(forecasts),
                    },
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
                pairs.groupby(["day", "reaction_min", "policy"], as_index=False)
                .mean(numeric_only=True)
                .drop(columns="seed")
            )
            overall = daily.groupby(["reaction_min", "policy"], as_index=False).mean(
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
        args.out or args.root / "scenario-reserve-bus",
    )
