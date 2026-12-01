"""Porównuje zapas i skrócenie jazdy na 301 przy zachowaniu godzin rozkładowych."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate_shared_ablation import _read_day

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.scenarios.frequency_blocks import rebuild_blocks
from krakbus.scenarios.frequency_noise import remap_frequency_noise
from krakbus.scenarios.protocol import FrequencyChange
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments, trip_l_min
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.inputs import _observation

PROTOCOL = Path("configs/experiments/pilot-301.json")


def _faster(net, model, noise, fraction, protocol):
    if fraction == 0:
        return noise
    rows = net.stop_times
    route = rows.trip_id.map(net.trips.route_id)
    following = rows.groupby("trip_id").stop_id.shift(-1)
    mask = np.zeros(len(rows), dtype=bool)
    for pair in protocol["segments"]:
        mask |= (
            rows.stop_id.eq(pair["stop_id"]) & following.eq(pair["to_stop"])
        ).to_numpy()
    mask &= route.eq("301").to_numpy()
    mask &= rows.dep_s.between(*protocol["window_s"], inclusive="left").to_numpy()
    if not mask.any():
        raise ValueError("Brak eksponowanych odcinków 301")
    travel = rows.t_s.to_numpy(float)
    actual = np.maximum(travel + base_increments(net, noise, model), model.min_travel_s)
    changed = np.maximum(actual * (1 - fraction), model.min_travel_s)
    eta = noise.eta.copy()
    eta[mask] += changed[mask] - actual[mask]
    return replace(noise, eta=eta)


def _networks(net, model, protocol):
    touched = net.trips.block_key.isin(
        net.trips.loc[net.trips.route_id.eq("301"), "block_key"]
    )
    first = net.trips.row_start.to_numpy(int)[touched]
    floor = max(
        float(trip_l_min(net, model)[touched].max()),
        float((net.stop_times.dep_s - net.stop_times.arr_s).iloc[first].max()),
    )
    all_routes = tuple(sorted(net.trips.route_id.unique()))
    variants = {"original": (net, 0.0)}
    for minutes in protocol["buffer_minutes"]:
        target, _ = rebuild_blocks(
            net,
            net,
            FrequencyChange(
                ("301",), "control", min_turnaround_s=int(np.ceil(floor)) + minutes * 60
            ),
            all_routes,
        )
        original_rows = net.stop_times.set_index(["trip_id", "stop_sequence"])
        target_rows = target.stop_times.set_index(["trip_id", "stop_sequence"]).reindex(
            original_rows.index
        )
        if not target_rows[["arr_s", "dep_s", "t_s"]].equals(
            original_rows[["arr_s", "dep_s", "t_s"]]
        ):
            raise ValueError("Zmiana rozkładowych godzin")
        variants["control" if minutes == 0 else f"buffer{minutes}"] = (target, 0.0)
    for fraction in protocol["speedup_fractions"]:
        variants[f"speed{int(fraction * 100)}"] = (variants["control"][0], fraction)
    variants["combined"] = (variants["buffer5"][0], 0.2)
    return variants, floor


def _resources(net):
    spans = net.trips.groupby("block_key").agg(
        start=("start_s", "min"), end=("end_s", "max")
    )
    return {
        "blocks": len(spans),
        "occupied_h": float((spans.end - spans.start).sum() / 3600),
    }


def _score(net, delay, control):
    rows, trips = net.stop_times, net.trips
    chosen = trips.route_id.eq("301").to_numpy()
    first = trips.row_start.to_numpy(int)
    last = first + trips.n_rows.to_numpy(int) - 1
    selected = rows.trip_id.map(trips.route_id).eq("301").to_numpy(copy=True)
    selected[first] = False
    positive = np.maximum(delay[selected], 0)
    course_time = (
        rows.arr_s.to_numpy()[last]
        + delay[last]
        - rows.dep_s.to_numpy()[first]
        - delay[first]
    )
    minimum = (
        rows.t_s.to_numpy()
        + delay[np.minimum(np.arange(len(rows)) + 1, len(rows) - 1)]
        - delay
    )
    outgoing = rows.seg_id.ge(0).to_numpy()
    if not np.isfinite(delay).all() or (minimum[outgoing] < 1 - 1e-6).any():
        raise ValueError("Niepoprawny czas jazdy w przebiegu")
    return {
        "n_arrivals": int(selected.sum()),
        "mean_late_s": float(positive.mean()),
        "over5_pct": float(100 * (delay[selected] > 300).mean()),
        "course_duration_s": float(course_time[chosen].mean()),
        "arrival_shift_s": float((delay[selected] - control[selected]).mean()),
        "early_departure_pct": float(100 * (delay[first[chosen]] < -1).mean()),
        "early_over1min_pct": float(100 * (delay[first[chosen]] < -60).mean()),
    }


def _day(net, registry, protocol, output, day, seeds):
    cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
    model = replace(cfg.model, min_travel_s=1.0)
    variants, floor = _networks(net, model, protocol)
    original_keys = pd.MultiIndex.from_frame(
        net.stop_times[["trip_id", "stop_sequence"]]
    )
    for seed in seeds:
        key = f"{day}-s{seed}"
        if completed_partition(output, key):
            continue
        original_noise = draw_noise(net, model, seed)
        delays = {}
        for name, (target, fraction) in variants.items():
            noise = remap_frequency_noise(net, target, original_noise, model, seed)
            noise = _faster(target, model, noise, fraction, protocol)
            selected = select_trips(target, None)
            starts = chronological_boundary(target, selected, noise, model, None)
            values = run_chronological(target, selected, noise, model, starts)
            target_keys = pd.MultiIndex.from_frame(
                target.stop_times[["trip_id", "stop_sequence"]]
            )
            delays[name] = (
                pd.Series(values, index=target_keys).reindex(original_keys).to_numpy()
            )
        scores = [
            {
                "day": day,
                "seed": seed,
                "variant": name,
                "turnaround_floor_s": floor,
                **_score(net, values, delays["control"]),
                **_resources(variants[name][0]),
            }
            for name, values in delays.items()
        ]
        write_partition(output, key, {"scores.parquet": pd.DataFrame(scores)})
        print(f"{day} seed {seed}: {len(scores)} wariantów", flush=True)


def main():
    """Sprawdza tożsamość źródeł i wznawia kompletne sparowane replikacje."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--day", choices=("2026-10-20", "2026-10-27", "2026-11-06"))
    args = parser.parse_args()
    protocol = json.loads(PROTOCOL.read_text())
    root = Path("data/processed/m6-20261107-v1")
    registry_path = Path(protocol["registry"])
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != protocol["registry_sha256"]:
        raise ValueError("Zmieniony rejestr")
    if (
        sha256(Path("docs/benchmarks/gps-delay-segments.csv"))
        != protocol["ranking_sha256"]
    ):
        raise ValueError("Zmieniony wybór odcinków")
    open_run(
        args.out,
        {
            "protocol_sha256": sha256(PROTOCOL),
            "script_sha256": sha256(Path(__file__)),
            "smoke": args.smoke,
        },
        resume=True,
    )
    registry = ModelRegistry.load(registry_path)
    for day, source in protocol["days"].items():
        if args.day and day != args.day:
            continue
        seeds = protocol["seeds"][:1] if args.smoke else protocol["seeds"]
        if all(completed_partition(args.out, f"{day}-s{seed}") for seed in seeds):
            continue
        net, plan, raw = _read_day(Path("data/raw_A/static"), root, day, source)
        gps_key = f"{day}-gps"
        if not completed_partition(args.out, gps_key):
            first_keys = net.stop_times.iloc[net.trips.row_start][
                ["trip_id", "stop_sequence"]
            ]
            observed = _observation(raw, plan).merge(
                first_keys, on=["trip_id", "stop_sequence"]
            )
            observed = observed.loc[
                observed.route_id.eq("301") & np.isfinite(observed.dep_delay_s)
            ]
            if observed.empty:
                raise ValueError("Brak początkowych odjazdów GPS na 301")
            write_partition(
                args.out,
                gps_key,
                {
                    "gps.parquet": pd.DataFrame(
                        [
                            {
                                "day": day,
                                "n": len(observed),
                                "early_over1min_pct": float(
                                    100 * observed.dep_delay_s.lt(-60).mean()
                                ),
                                "median_start_delay_s": float(
                                    observed.dep_delay_s.median()
                                ),
                            }
                        ]
                    )
                },
            )
        _day(net, registry, protocol, args.out, day, seeds)
        if args.smoke:
            break


if __name__ == "__main__":
    main()
