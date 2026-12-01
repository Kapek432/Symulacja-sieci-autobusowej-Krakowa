"""Porównuje GPS i DES na wspólnych kursach i testuje czekanie na początku kursu."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate_shared_ablation import _read_day
from pilot_301 import _faster, _resources, _score

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.scenarios.frequency_noise import remap_frequency_noise
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.inputs import _observation

PROTOCOL = Path("configs/experiments/starts-301.json")


def _reserve(net, minutes, protocol):
    trips, rows = net.trips.copy(), net.stop_times.copy()
    parent = trips.index.get_indexer(trips.prev_trip)
    eligible = trips.route_id.eq("301") & trips.start_s.between(
        *protocol["window_s"], inclusive="left"
    )
    shifts = np.zeros(len(trips))
    for p, q in enumerate(parent):
        if q < 0:
            continue
        if q >= p:
            raise ValueError("Nieuporządkowane oryginalne obiegi")
        shifts[p] = shifts[q] + (minutes * 60 if eligible.iloc[p] else 0)
    rows["arr_s"] += np.repeat(shifts, trips.n_rows)
    rows["dep_s"] += np.repeat(shifts, trips.n_rows)
    trips["start_s"] += shifts
    trips["end_s"] += shifts
    trips["layover_in_s"] = trips.start_s - trips.prev_trip.map(trips.end_s)
    return replace(net, trips=trips, stop_times=rows)


def _support(net, plan, raw):
    observed = _observation(raw, plan)
    observed = observed.loc[observed.route_id.eq("301")]
    keys = net.stop_times[["trip_id", "stop_sequence"]].reset_index(names="row")
    first = net.trips.row_start.to_numpy(int)
    starts = observed.merge(
        keys.loc[keys.row.isin(first)],
        on=["trip_id", "stop_sequence"],
        validate="one_to_one",
    )
    starts = starts.loc[np.isfinite(starts.dep_delay_s)]
    arrivals = observed.merge(
        keys, on=["trip_id", "stop_sequence"], validate="one_to_one"
    )
    arrivals = arrivals.loc[np.isfinite(arrivals.arr_delay_s)]
    if starts.empty or arrivals.empty:
        raise ValueError("Brak wspólnej próby GPS/DES")
    return starts, arrivals


def _matched(delay, starts, arrivals):
    start = delay[starts.row.to_numpy(int)]
    actual_start = starts.dep_delay_s.to_numpy()
    return {
        "start_n": len(start),
        "start_mae_s": float(np.abs(start - actual_start).mean()),
        "start_bias_s": float((start - actual_start).mean()),
        "start_early_pct": float(100 * (start < -60).mean()),
        "arrival_n": len(arrivals),
        "arrival_mae_s": float(
            np.abs(
                delay[arrivals.row.to_numpy(int)] - arrivals.arr_delay_s.to_numpy()
            ).mean()
        ),
    }


def main():
    """Sprawdza wejścia i zapisuje niezmienne wyniki wspólnych replikacji."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--day", choices=("2026-10-20", "2026-10-27", "2026-11-06"))
    parser.add_argument("--smoke", action="store_true")
    args = parser.parse_args()
    protocol = json.loads(PROTOCOL.read_text())
    registry_path = Path(protocol["registry"])
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != protocol["registry_sha256"]:
        raise ValueError("Zmieniony rejestr modeli")
    if (
        sha256(Path("docs/benchmarks/gps-delay-segments.csv"))
        != protocol["ranking_sha256"]
    ):
        raise ValueError("Zmieniony wybór odcinków")
    dependencies = [
        "src/krakbus/sim/chronological.py",
        "tools/network_experiments/pilot_301.py",
        "src/krakbus/sim/model.py",
    ]
    open_run(
        args.out,
        {
            "protocol_sha256": sha256(PROTOCOL),
            "script_sha256": sha256(Path(__file__)),
            "dependencies": {path: sha256(Path(path)) for path in dependencies},
            "smoke": args.smoke,
        },
        resume=True,
    )
    registry = ModelRegistry.load(registry_path)
    seeds = protocol["seeds"][:1] if args.smoke else protocol["seeds"]
    for day, source in protocol["days"].items():
        if args.day and args.day != day:
            continue
        if all(completed_partition(args.out, f"{day}-s{seed}") for seed in seeds):
            continue
        net, plan, raw = _read_day(
            Path("data/raw_A/static"),
            Path("data/processed/m6-20261107-v1"),
            day,
            source,
        )
        starts, arrivals = _support(net, plan, raw)
        cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
        model = replace(cfg.model, min_travel_s=1.0)
        variants = {
            "legacy": (net, False, 0.0),
            "held": (net, True, 0.0),
            "speed10": (net, True, 0.1),
            "speed20": (net, True, 0.2),
        }
        variants.update(
            {
                f"reserve{minutes}": (_reserve(net, minutes, protocol), True, 0.0)
                for minutes in (2, 5, 8)
            }
        )
        for seed in seeds:
            key = f"{day}-s{seed}"
            if completed_partition(args.out, key):
                continue
            noise = draw_noise(net, model, seed)
            forecasts = {}
            for name, (target, held, fraction) in variants.items():
                current = remap_frequency_noise(net, target, noise, model, seed)
                current = _faster(target, model, current, fraction, protocol)
                selected = select_trips(target, None)
                boundary = chronological_boundary(
                    target, selected, current, model, None
                )
                delay = run_chronological(
                    target, selected, current, model, boundary, not_before_schedule=held
                )
                shift = (
                    target.stop_times.arr_s.to_numpy() - net.stop_times.arr_s.to_numpy()
                )
                forecasts[name] = (delay, delay + shift)
                if held and (delay[target.trips.row_start.to_numpy(int)] < 0).any():
                    raise ValueError("Za wczesny początkowy odjazd")
            row_route = (
                net.stop_times.trip_id.map(net.trips.route_id)
                .eq("301")
                .to_numpy(copy=True)
            )
            row_route[net.trips.row_start.to_numpy(int)] = False
            scores = []
            for name, (own_delay, actual_delay) in forecasts.items():
                target = variants[name][0]
                if not target.trips[["block_key", "prev_trip"]].equals(
                    net.trips[["block_key", "prev_trip"]]
                ):
                    raise ValueError("Zmienione oryginalne obiegi")
                scores.append(
                    {
                        "day": day,
                        "seed": seed,
                        "variant": name,
                        **_score(net, actual_delay, forecasts["held"][1]),
                        **_matched(actual_delay, starts, arrivals),
                        **_resources(target),
                        "own_plan_late_s": float(
                            np.maximum(own_delay[row_route], 0).mean()
                        ),
                        "gps_early_pct": float(100 * starts.dep_delay_s.lt(-60).mean()),
                        "gps_start_median_s": float(starts.dep_delay_s.median()),
                    }
                )
            write_partition(args.out, key, {"scores.parquet": pd.DataFrame(scores)})
            print(f"{day} seed {seed}: 7 wariantów", flush=True)
        if args.smoke:
            break


if __name__ == "__main__":
    main()
