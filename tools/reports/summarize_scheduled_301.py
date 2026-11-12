"""Zestawia pełne sparowane wyniki 301 wraz z wrażliwością na skrajne losowania."""

import json

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition


def main():
    run = ROOT / "data/processed/scheduled-start-refit-v1/reserve-301-v2"
    contract = json.loads((run / "run.json").read_text())["identity"]
    frames = []
    for day in contract["days"]:
        for seed in contract["seeds"]:
            key = f"{day}-s{seed}"
            if not completed_partition(run, key):
                raise ValueError("Brak kompletnego przebiegu " + key)
            frame = pd.read_parquet(run / "partitions" / key / "scores.parquet")
            if (
                set(frame.variant) != set(contract["variants"])
                or len(frame) != 4
                or not frame.early_starts.eq(0).all()
            ):
                raise ValueError("Niekompletne warianty albo przedwczesne starty")
            frames.append(frame)
    frame = pd.concat(frames, ignore_index=True)
    metrics = [
        "mean_late_s",
        "own_plan_late_s",
        "arrival_shift_s",
        "blocks",
        "occupied_h",
        "over5_pct",
    ]
    means = frame.groupby(["seed", "variant"])[metrics].mean()
    draws = np.random.default_rng(1301).integers(
        0, len(contract["seeds"]), (5000, len(contract["seeds"]))
    )
    results = {}
    for variant in contract["variants"]:
        part = means.xs(variant, level="variant").loc[contract["seeds"]]
        delta = part - means.xs("baseline", level="variant").loc[contract["seeds"]]
        results[variant] = {"mean": part.mean().to_dict(), "delta_vs_baseline": {}}
        for metric in metrics:
            ci = np.quantile(
                delta[metric].to_numpy()[draws].mean(axis=1), [0.025, 0.975]
            )
            results[variant]["delta_vs_baseline"][metric] = {
                "mean": float(delta[metric].mean()),
                "ci95": ci.tolist(),
            }
    base = frame.loc[frame.variant.eq("baseline")]
    seed_accuracy = base.groupby("seed")[["start_mae_s", "arrival_mae_s"]].mean()
    summary = {
        "identity": contract,
        "run_sha256": sha256(run / "run.json"),
        "n_runs": len(frame),
        "baseline_accuracy": base[
            ["start_mae_s", "start_bias_s", "start_early_pct", "arrival_mae_s"]
        ]
        .mean()
        .to_dict(),
        "counts": base.groupby("day")[["start_n", "arrival_n"]]
        .first()
        .astype(int)
        .to_dict("index"),
        "results": results,
        "baseline_accuracy_by_seed": seed_accuracy.to_dict("index"),
        "baseline_accuracy_by_day": base.groupby("day")[
            ["start_mae_s", "arrival_mae_s"]
        ]
        .mean()
        .to_dict("index"),
        "baseline_replication_mae_quantiles_s": base.arrival_mae_s.quantile(
            [0, 0.5, 0.9, 1]
        ).to_dict(),
        "note": "Pair seeds after equal-weight averaging three fixed days. Delays against original and changed schedules are separate. GPS accuracy evaluated only for unmodified baseline. Every planned seed remains in the reported means, including extreme realizations.",
    }
    path = ROOT / "docs/benchmarks/scheduled-refit-301.json"
    path.write_text(json.dumps(summary, indent=2, allow_nan=False) + "\n")


if __name__ == "__main__":
    main()
