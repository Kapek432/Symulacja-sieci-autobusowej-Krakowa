"""Rozkłada wynik kalibracji 179 na składniki bez zmiany modelu ani jego wyboru."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY, summarize
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import simulate


def diagnose(root: Path, output: Path) -> dict:
    """Ocenia oba zamrożone modele wyłącznie na calib i niezależnych seedach.

    Args:
        root: Katalog eksperymentu z migawką i zakończonym fitem s179.
        output: Nowy katalog diagnostyki; istniejący jest chroniony.

    Returns:
        Wkłady rodzin i cech, pełne wyniki oraz kwantyle opóźnień na calib.
    """
    if output.exists():
        raise ValueError("wybierz nowy katalog diagnostyki")
    snapshot = root / "calib/179-chronological-20261027-v1"
    context = CalibrationContext.load(snapshot, ["179"])
    fit = root / "fit-s179"
    verify_snapshot(fit / "prepared")
    features = pd.read_parquet(fit / "prepared/objective.parquet").set_index("feature")
    comparison = pd.read_parquet(fit / "comparison.parquet")
    comparison["gain"] = comparison.weight * (
        comparison.baseline_error - comparison.fitted_error
    )
    output.mkdir(parents=True)
    keys = context.support.observed.loc[
        np.isfinite(context.support.observed.arr_delay_s), KEY
    ]
    observed = keys.merge(context.support.observed, on=KEY, validate="one_to_one")
    replications = []
    for variant, path in [
        ("baseline", snapshot / "sim.yaml"),
        ("fitted", fit / "best.yaml"),
    ]:
        config = load_sim_config(path)
        for seed in [404, 505, 606, 707, 808, 909, 1010, 1111, 1212, 1313]:
            frames = []
            for day, network in context.networks.items():
                events, _ = simulate(
                    network,
                    config,
                    ["179"],
                    "diagnose66",
                    context.day_seed(seed, day),
                    "fast",
                    context.end_delays[day],
                )
                frames.append(events)
            events = pd.concat(frames, ignore_index=True)
            summary = summarize(events, context.support, source="sim")
            normalized = (
                summary.value.reindex(features.index) - features.value
            ).abs() / features.scale
            contribution = features.weight * normalized
            matched = keys.merge(events, on=KEY, validate="one_to_one")
            if len(matched) != len(keys):
                raise ValueError("utrata wsparcia dobrych przyjazdów")
            row = {
                "variant": variant,
                "seed": seed,
                "distance": FrozenObjective(features).distance(summary),
                "family_contributions": contribution.groupby(features.family)
                .sum()
                .to_dict(),
                "feature_contributions": contribution.to_dict(),
                "delay_quantiles_s": {
                    str(q): float(matched.arr_delay_s.quantile(q))
                    for q in [0.1, 0.5, 0.9, 0.95, 0.99]
                },
            }
            replications.append(row)
            print(variant, seed, row["distance"], flush=True)
    result = {
        "partition": "calib",
        "days": list(context.networks),
        "model_selection_changed": False,
        "snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "baseline_sha256": sha256(snapshot / "sim.yaml"),
        "fitted_sha256": sha256(fit / "best.yaml"),
        "n_arrivals": len(observed),
        "observed_delay_quantiles_s": {
            str(q): float(observed.arr_delay_s.quantile(q))
            for q in [0.1, 0.5, 0.9, 0.95, 0.99]
        },
        "training_comparison": json.loads(comparison.to_json(orient="records")),
        "replications": replications,
    }
    (output / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    diagnose(args.root, args.output)
