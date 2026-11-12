"""Zapisuje źródło skrajnego losowania 301 bez zmiany próby lub parametrów."""

import json
from dataclasses import asdict
from pathlib import Path

import numpy as np
from evaluate_shared_ablation import _read_day

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT, load_config
from krakbus.sim.noise import draw_noise


def main():
    day, seed = "2026-11-06", 21
    registry = ROOT / "configs/calib/scheduled-start-v2"
    protocol = json.loads((ROOT / "configs/experiments/starts-301.json").read_text())
    net, _, _ = _read_day(
        load_config().data.raw_dir / "static",
        ROOT / "data/processed/m6-20261107-v1",
        day,
        protocol["days"][day],
    )
    cfg, _ = ModelRegistry.load(registry).resolve(sorted(net.trips.route_id.unique()))
    noise = draw_noise(net, cfg.model, seed)
    index = int(np.argmax(noise.eta))
    row = net.stop_times.iloc[index]
    route = str(net.trips.loc[row.trip_id, "route_id"])
    result = {
        "day": day,
        "seed": seed,
        "registry_sha256": sha256(registry / "snapshot.json"),
        "script_sha256": sha256(Path(__file__)),
        "noise_code_sha256": sha256(ROOT / "src/krakbus/sim/noise.py"),
        "source": protocol["days"][day],
        "route_id": route,
        "trip_id": str(row.trip_id),
        "stop_sequence": int(row.stop_sequence),
        "eta_s": float(noise.eta[index]),
        "local_eta": asdict(cfg.model.routes[route].eta),
        "day_effect_s": noise.e_d,
        "max_abs_shared_noise_s": float(np.abs(noise.u).max()),
        "interpretation": "Extreme positive Student-t innovation on one route 301 segment. This seed remains in all paired scenario means; no clipping or refitting was performed from this diagnostic.",
    }
    if route != "301" or result["eta_s"] < 86400:
        raise ValueError("Zmienione źródło skrajnego przebiegu")
    (ROOT / "docs/benchmarks/scheduled-refit-301-tail.json").write_text(
        json.dumps(result, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
