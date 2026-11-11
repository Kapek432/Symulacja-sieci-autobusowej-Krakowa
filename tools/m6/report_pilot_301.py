"""Agreguje sparowany pilotaż 301 i rysuje efekt wraz z kosztem pojazdów."""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.artifacts import completed_partition

LABELS = {
    "original": "Oryginalne obiegi",
    "control": "Kontrola po przydziale",
    "buffer2": "Zapas +2 min",
    "buffer5": "Zapas +5 min",
    "buffer8": "Zapas +8 min",
    "speed10": "Jazda -10%",
    "speed20": "Jazda -20%",
    "combined": "Zapas +5 min i jazda -20%",
}
METRICS = (
    "mean_late_s",
    "over5_pct",
    "course_duration_s",
    "arrival_shift_s",
    "early_over1min_pct",
    "blocks",
    "occupied_h",
)


def main():
    """Wymaga pełnej próby i zapisuje zmienność losową dla trzech ustalonych dób."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    protocol_path = Path("configs/experiments/pilot-301.json")
    protocol = json.loads(protocol_path.read_text())
    identity = json.loads((args.run / "run.json").read_text())["identity"]
    if identity["protocol_sha256"] != sha256(protocol_path) or identity["smoke"]:
        raise ValueError("Niepełny lub niezgodny protokół")
    scores, gps = [], []
    for day in protocol["days"]:
        if not completed_partition(args.run, f"{day}-gps"):
            raise ValueError("Brak obserwacji doby")
        gps.append(pd.read_parquet(args.run / "partitions" / f"{day}-gps/gps.parquet"))
        for seed in protocol["seeds"]:
            key = f"{day}-s{seed}"
            if not completed_partition(args.run, key):
                raise ValueError(f"Brak partycji {key}")
            frame = pd.read_parquet(args.run / "partitions" / key / "scores.parquet")
            if set(frame.variant) != set(LABELS) or frame.variant.duplicated().any():
                raise ValueError("Niekompletne warianty")
            scores.append(frame)
    scores = pd.concat(scores, ignore_index=True)
    mean_seed = scores.groupby(["seed", "variant"])[list(METRICS)].mean()
    mean = mean_seed.groupby("variant").mean()
    draws = np.random.default_rng(301).integers(
        0, len(protocol["seeds"]), (5000, len(protocol["seeds"]))
    )
    results = {}
    for variant in LABELS:
        results[variant] = {"mean": mean.loc[variant].to_dict()}
        for reference in ("control", "original"):
            paired = mean_seed.xs(variant, level="variant") - mean_seed.xs(
                reference, level="variant"
            )
            deltas = {}
            for metric in METRICS:
                values = paired[metric].to_numpy()
                low, high = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
                deltas[metric] = {
                    "mean": float(values.mean()),
                    "low": float(low),
                    "high": float(high),
                }
            results[variant][f"delta_vs_{reference}"] = deltas
    payload = {
        "identity": identity,
        "days": list(protocol["days"]),
        "replications_per_day": len(protocol["seeds"]),
        "n_runs": len(scores),
        "results": results,
        "gps_starts": pd.concat(gps).to_dict("records"),
        "daily": scores.groupby(["day", "variant"])[list(METRICS)]
        .mean()
        .reset_index()
        .to_dict("records"),
    }
    Path("docs/benchmarks/pilot-301.json").write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    )
    variants = [name for name in LABELS if name not in ("original", "control")]
    fig, (effects, cost) = plt.subplots(1, 2, figsize=(11, 4), layout="constrained")
    change = [results[name]["delta_vs_control"]["mean_late_s"] for name in variants]
    values = np.array([row["mean"] for row in change])
    effects.barh(
        [LABELS[name] for name in variants],
        values,
        xerr=np.array(
            [
                [v - row["low"] for v, row in zip(values, change, strict=True)],
                [row["high"] - v for v, row in zip(values, change, strict=True)],
            ]
        ),
        color="#16648c",
        capsize=3,
    )
    effects.axvline(0, color="gray", lw=1)
    effects.axvline(
        results["original"]["delta_vs_control"]["mean_late_s"]["mean"],
        color="#555555",
        ls="--",
        label="Oryginalne obiegi",
    )
    effects.legend(fontsize=8)
    effects.set_xlabel("Zmiana średniego spóźnienia [s], opisowe 95% CI")
    effects.set_title("Efekt względem kontroli po przydziale")
    cost.barh(
        [LABELS[name] for name in variants],
        [results[name]["delta_vs_control"]["occupied_h"]["mean"] for name in variants],
        color="#b05c23",
    )
    cost.set_xlabel("Dodatkowe godziny zajęcia pojazdów na dobę")
    cost.set_title("Koszt rozkładowy względem kontroli")
    cost.axvline(
        results["original"]["delta_vs_control"]["occupied_h"]["mean"],
        color="#555555",
        ls="--",
        label="Oryginalne obiegi",
    )
    fig.suptitle("Pilotaż linii 301 na trzech dobach")
    for ax in (effects, cost):
        ax.invert_yaxis()
        ax.grid(axis="x", alpha=0.2)
    fig.savefig("docs/figures/m6/pilot-301.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
