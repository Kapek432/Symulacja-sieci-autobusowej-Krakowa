"""Zestawia wspólną próbę GPS/DES i interwencje 301 z zachowanymi obiegami."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from evaluate_shared_ablation import _read_day
from starts_301 import _support

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.sim.model import base_increments, chronological_increment
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition

LABELS = {
    "legacy": "Dotychczasowy DES",
    "held": "Czekanie na początku",
    "speed10": "Jazda -10%",
    "speed20": "Jazda -20%",
    "reserve2": "Zapas +2 min",
    "reserve5": "Zapas +5 min",
    "reserve8": "Zapas +8 min",
}
METRICS = (
    "start_mae_s",
    "start_bias_s",
    "start_early_pct",
    "arrival_mae_s",
    "mean_late_s",
    "own_plan_late_s",
    "arrival_shift_s",
    "course_duration_s",
    "blocks",
    "occupied_h",
)


def _growth(protocol):
    from dataclasses import replace

    registry_path = Path(protocol["registry"])
    if sha256(registry_path / "snapshot.json") != protocol["registry_sha256"]:
        raise ValueError("Zmieniony rejestr analizy przyrostów")
    registry = ModelRegistry.load(registry_path)
    result = []
    for day, source in protocol["days"].items():
        net, plan, raw = _read_day(
            Path("data/raw_A/static"),
            Path("data/processed/m6-20261107-v1"),
            day,
            source,
        )
        starts, arrivals = _support(net, plan, raw)
        last = net.trips.row_start + net.trips.n_rows - 1
        ends = arrivals.loc[arrivals.row.isin(last)]
        pairs = starts[["trip_id", "dep_delay_s"]].merge(
            ends[["trip_id", "arr_delay_s"]], on="trip_id", validate="one_to_one"
        )
        if pairs.empty:
            raise ValueError("Brak par początku i końca kursu")
        observed = (pairs.arr_delay_s - pairs.dep_delay_s).to_numpy()
        positions = net.trips.index.get_indexer(pairs.trip_id)
        cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
        model = replace(cfg.model, min_travel_s=1.0)
        outgoing = net.stop_times.seg_id.ge(0).to_numpy()
        for seed in protocol["seeds"]:
            noise = draw_noise(net, model, seed)
            increments = base_increments(net, noise, model)
            increments[outgoing] = chronological_increment(
                increments[outgoing], net.stop_times.t_s.to_numpy()[outgoing], model
            )
            # W tym modelu przyrost końcowy jest sumą przyrostów odcinków.
            # Czekanie przed pierwszym odjazdem przesuwa obydwa końce kursu.
            predicted = np.add.reduceat(increments, net.trips.row_start.to_numpy(int))[
                positions
            ]
            result.append(
                {
                    "day": day,
                    "seed": seed,
                    "n": len(pairs),
                    "gps_mean_growth_s": float(observed.mean()),
                    "des_mean_growth_s": float(predicted.mean()),
                    "growth_mae_s": float(np.abs(predicted - observed).mean()),
                }
            )
    return result


def main():
    """Sprawdza komplet replikacji i zapisuje sparowane przedziały różnic."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    protocol_path = Path("configs/experiments/starts-301.json")
    protocol = json.loads(protocol_path.read_text())
    identity = json.loads((args.run / "run.json").read_text())["identity"]
    if identity["protocol_sha256"] != sha256(protocol_path) or identity["smoke"]:
        raise ValueError("Niezgodny protokół")
    frames = []
    for day in protocol["days"]:
        for seed in protocol["seeds"]:
            key = f"{day}-s{seed}"
            if not completed_partition(args.run, key):
                raise ValueError(f"Brak partycji {key}")
            frame = pd.read_parquet(args.run / "partitions" / key / "scores.parquet")
            if frame.variant.duplicated().any() or set(frame.variant) != set(LABELS):
                raise ValueError("Niekompletne warianty")
            if frame.start_n.nunique() != 1 or frame.arrival_n.nunique() != 1:
                raise ValueError("Różna próba porównania")
            frames.append(frame)
    scores = pd.concat(frames, ignore_index=True)
    means = scores.groupby(["seed", "variant"])[list(METRICS)].mean()
    draws = np.random.default_rng(1301).integers(
        0, len(protocol["seeds"]), (5000, len(protocol["seeds"]))
    )
    results = {}
    for variant in LABELS:
        result = {"mean": means.xs(variant, level="variant").mean().to_dict()}
        for reference in ("legacy", "held"):
            pair = means.xs(variant, level="variant") - means.xs(
                reference, level="variant"
            )
            result[f"delta_vs_{reference}"] = {}
            for metric in METRICS:
                values = pair[metric].to_numpy()
                low, high = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
                result[f"delta_vs_{reference}"][metric] = {
                    "mean": float(values.mean()),
                    "low": float(low),
                    "high": float(high),
                }
        results[variant] = result
    counts = scores.groupby("day")[
        ["start_n", "arrival_n", "gps_early_pct", "gps_start_median_s"]
    ].first()
    payload = {
        "identity": identity,
        "n_runs": len(scores),
        "days": list(protocol["days"]),
        "counts": counts.to_dict(orient="index"),
        "course_growth": _growth(protocol),
        "results": results,
        "daily": scores.groupby(["day", "variant"])[list(METRICS)]
        .mean()
        .reset_index()
        .to_dict("records"),
    }
    Path("docs/benchmarks/starts-301.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    )
    variants = ("held", "speed10", "speed20", "reserve2", "reserve5", "reserve8")
    fig, (error, time) = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    baseline = ("legacy", "held")
    error.bar(
        [LABELS[v] for v in baseline],
        [results[v]["mean"]["start_mae_s"] for v in baseline],
        color=["#777777", "#16648c"],
    )
    error.set(
        ylabel="MAE początkowego odjazdu względem GPS [s]",
        title="Te same obserwowane kursy",
    )
    error.bar_label(error.containers[0], fmt="%.1f", padding=3)
    time.barh(
        [LABELS[v] for v in variants],
        [results[v]["mean"]["arrival_shift_s"] for v in variants],
        color="#b05c23",
    )
    time.invert_yaxis()
    time.axvline(0, color="gray")
    time.set(
        xlabel="Zmiana faktycznej godziny przyjazdu [s]",
        title="Względem wariantu z czekaniem",
    )
    for ax in (error, time):
        ax.grid(alpha=0.2)
    fig.savefig("docs/figures/m6/starts-301.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
