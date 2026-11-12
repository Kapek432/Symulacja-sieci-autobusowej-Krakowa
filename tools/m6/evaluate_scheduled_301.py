"""Ponawia interwencje zapasu 301 bez arbitralnego skracania czasu jazdy."""

import json
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT, load_config
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)


def main():
    from evaluate_scheduled_refit import final_registry
    from evaluate_shared_ablation import _read_day
    from pilot_301 import _resources, _score
    from starts_301 import _matched, _reserve, _support

    root = ROOT / "data/processed/scheduled-start-refit-v1"
    registry_path, _ = final_registry(root)
    registry = ModelRegistry.load(registry_path)
    original = ROOT / "configs/experiments/starts-301.json"
    protocol = json.loads(original.read_text())
    if (
        sha256(ROOT / "docs/benchmarks/gps-delay-segments.csv")
        != protocol["ranking_sha256"]
    ):
        raise ValueError("Zmieniony wybór linii z danych GPS")
    contract = {
        "reference_protocol_sha256": sha256(original),
        "registry_sha256": sha256(registry_path / "snapshot.json"),
        "variants": ["baseline", "reserve2", "reserve5", "reserve8"],
        "model_revision": "scheduled-start-v2",
        "days": protocol["days"],
        "seeds": protocol["seeds"],
        "window_s": protocol["window_s"],
        "script_sha256": sha256(Path(__file__)),
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/m6/starts_301.py",
                "tools/m6/pilot_301.py",
                "tools/m6/evaluate_shared_ablation.py",
            ),
        ),
        "dependencies": {
            name: sha256(ROOT / name)
            for name in [
                "tools/m6/starts_301.py",
                "tools/m6/pilot_301.py",
                "tools/m6/evaluate_shared_ablation.py",
                "src/krakbus/sim/chronological.py",
                "src/krakbus/sim/model.py",
            ]
        },
    }
    output = root / "reserve-301-v2"
    open_run(output, contract, resume=True)
    for day, source in protocol["days"].items():
        if all(
            completed_partition(output, f"{day}-s{seed}") for seed in protocol["seeds"]
        ):
            continue
        net, plan, raw = _read_day(
            load_config().data.raw_dir / "static",
            ROOT / "data/processed/m6-20261107-v1",
            day,
            source,
        )
        starts, arrivals = _support(net, plan, raw)
        cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
        model = cfg.model
        if model.not_before_schedule is not True or model.min_travel_s != 1:
            raise ValueError("Interwencja wymaga nowego modelu z czekaniem")
        variants = {
            "baseline": net,
            **{f"reserve{m}": _reserve(net, m, protocol) for m in [2, 5, 8]},
        }
        for seed in protocol["seeds"]:
            key = f"{day}-s{seed}"
            if completed_partition(output, key):
                continue
            # Interwencja przesuwa wyłącznie plan. Identyczne klucze i kolejność
            # kursów pozwalają użyć dokładnie tych samych losowań i próby GPS.
            noise = draw_noise(net, model, seed)
            forecasts = {}
            for name, target in variants.items():
                if not target.trips[["block_key", "prev_trip"]].equals(
                    net.trips[["block_key", "prev_trip"]]
                ) or not target.stop_times[["trip_id", "stop_sequence", "t_s"]].equals(
                    net.stop_times[["trip_id", "stop_sequence", "t_s"]]
                ):
                    raise ValueError("Zmiana obiegów, odcinków albo kolejności")
                selected = select_trips(target, None)
                boundary = chronological_boundary(target, selected, noise, model, None)
                own = run_chronological(target, selected, noise, model, boundary)
                if (
                    not np.isfinite(own).all()
                    or (own[target.trips.row_start.to_numpy(int)] < 0).any()
                ):
                    raise ValueError("Niepoprawny czas albo przedwczesny start")
                shift = (
                    target.stop_times.arr_s.to_numpy() - net.stop_times.arr_s.to_numpy()
                )
                forecasts[name] = (own, own + shift)
            rows = []
            for name, (own, actual) in forecasts.items():
                target = variants[name]
                route_rows = (
                    target.stop_times.trip_id.map(target.trips.route_id)
                    .eq("301")
                    .to_numpy(copy=True)
                )
                route_rows[target.trips.row_start.to_numpy(int)] = False
                rows.append(
                    {
                        "day": day,
                        "seed": seed,
                        "variant": name,
                        **_score(net, actual, forecasts["baseline"][1]),
                        **_resources(target),
                        "own_plan_late_s": float(np.maximum(own[route_rows], 0).mean()),
                        "early_starts": 0,
                        **(
                            _matched(actual, starts, arrivals)
                            if name == "baseline"
                            else {}
                        ),
                    }
                )
            write_partition(output, key, {"scores.parquet": pd.DataFrame(rows)})
        print(day, "30/30 paired replications", flush=True)


if __name__ == "__main__":
    main()
