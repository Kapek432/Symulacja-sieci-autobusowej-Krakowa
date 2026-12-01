"""Publikuje ocenę stabilności aktualnego modelu linii 301."""

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition


def seal_histories(root, selection, protocol):
    """Wiąże wybór modelu z niezmiennymi historiami obu ukończonych restartów."""
    records = selection["restarts"]
    if sorted(row["sampler_seed"] for row in records) != sorted(
        protocol["sampler_seeds"]
    ):
        raise ValueError("Niezgodne restarty")
    sources, histories = {}, []
    for record in records:
        relative = f"fit-{record['sampler_seed']}/trials.parquet"
        path = root / relative
        frame = pd.read_parquet(path)
        complete = frame.loc[frame.state.eq("COMPLETE"), "value"]
        if (
            len(frame) != protocol["trials_per_restart"]
            or len(frame) != record["n_trials"]
            or sorted(frame.number.tolist()) != list(range(len(frame)))
            or not frame.state.isin(["COMPLETE", "FAIL"]).all()
            or complete.empty
            or not np.isfinite(complete).all()
            or float(complete.min()) != record["best_value"]
        ):
            raise ValueError("Nieukończona albo niespójna historia fitu")
        sources[relative] = path
        histories.append(
            {
                "path": relative,
                "sha256": sha256(path),
                "sampler_seed": record["sampler_seed"],
                "n_trials": len(frame),
                "best_value": float(complete.min()),
                "states": {
                    key: int(value) for key, value in frame.state.value_counts().items()
                },
            }
        )
    snapshot = create_snapshot(
        root, "fit-history-provenance", {"restarts": histories}, {}, sources
    )
    return {
        "manifest_sha256": sha256(snapshot / "snapshot.json"),
        "restarts": histories,
    }


def main():
    protocol_path = ROOT / "configs/experiments/tail-301.yaml"
    protocol = yaml.safe_load(protocol_path.read_text())
    root = ROOT / protocol["output"]
    output = root / "evaluation"
    identity = json.loads((output / "run.json").read_text())["identity"]
    if identity["protocol_sha256"] != sha256(protocol_path):
        raise ValueError("Zmieniony protokół")
    if identity["selection_sha256"] != sha256(root / "selection.json"):
        raise ValueError("Zmieniony wybór modelu")
    for name, digest in identity["runtime"].items():
        if sha256(ROOT / name) != digest:
            raise ValueError("Zmieniony kod obliczeń: " + name)
    evaluation = json.loads((ROOT / protocol["evaluation_protocol"]).read_text())
    if identity["evaluation_protocol_sha256"] != sha256(
        ROOT / protocol["evaluation_protocol"]
    ):
        raise ValueError("Zmieniony protokół oceny")
    frames = []
    for day in evaluation["days"]:
        seeds = list(evaluation["seeds"])
        if day == protocol["stress_day"]:
            seeds += list(
                range(
                    protocol["stress_seeds"]["start"], protocol["stress_seeds"]["stop"]
                )
            )
        for seed in seeds:
            key = f"{day}-s{seed}"
            if not completed_partition(output, key):
                raise ValueError("Niepełna ocena: " + key)
            frame = pd.read_parquet(output / "partitions" / key / "scores.parquet")
            if (
                len(frame) != 2
                or set(frame.variant) != {"current", "tail_df5"}
                or not frame.day.eq(day).all()
                or not frame.seed.eq(seed).all()
            ):
                raise ValueError("Niespójna para: " + key)
            frames.append(frame)
    scores = pd.concat(frames, ignore_index=True)
    # Publiczna ocena przedstawia wyłącznie aktualne parametry linii 301.
    scores = scores.loc[scores.variant.eq("tail_df5")].copy()
    scores["variant"] = "des"
    selection = json.loads((root / "selection.json").read_text())
    if sha256(ROOT / selection["candidate"]) != selection["candidate_sha256"]:
        raise ValueError("Zmieniony model")
    summary = []
    for (cohort, variant), group in scores.groupby(["cohort", "variant"]):
        summary.append(
            {
                "cohort": cohort,
                "variant": variant,
                "runs": len(group),
                "arrival_mae_s": float(
                    group.groupby("day").arrival_mae_s.mean().mean()
                ),
                "arrival_rmse_s": float(
                    np.sqrt(
                        group.assign(mse=group.arrival_rmse_s**2)
                        .groupby("day")
                        .mse.mean()
                        .mean()
                    )
                ),
                "median_replication_mae_s": float(group.arrival_mae_s.median()),
                "p90_replication_mae_s": float(group.arrival_mae_s.quantile(0.9)),
                "max_eta_s": float(group.max_eta_s.max()),
                "n_innovations": int(group.n_innovations.sum()),
                **{
                    f"eta_gt_{t}s": int(group[f"eta_gt_{t}s"].sum())
                    for t in protocol["positive_innovation_thresholds_s"]
                },
                "max_arrival_delay_s": float(group.max_arrival_delay_s.max()),
            }
        )
    published = {
        "identity": identity,
        "selection": {
            key: value
            for key, value in selection.items()
            if key not in ["reference_training_distance", "restarts"]
        },
        "fit_histories": seal_histories(root, selection, protocol),
        "summary": summary,
        "publisher_sha256": sha256(Path(__file__)),
        "metric_definitions": {
            "summary_arrival_mae_s": "mean across replications, equal weight of service days",
            "summary_arrival_rmse_s": "sqrt(mean squared RMSE across replications, equal weight of service days)",
            "by_day_mean_replication_arrival_rmse_s": "arithmetic mean of replication RMSE; distinct from pooled RMSE",
            "eta_threshold_counts": "positive individual innovations on active route 301 segments; all replications retained",
        },
        "by_day": scores.groupby(["cohort", "day", "variant"])[
            [
                "arrival_mae_s",
                "arrival_rmse_s",
                "start_mae_s",
                "arrival_n",
                "start_n",
                "schedule_arrival_mae_s",
                "schedule_arrival_rmse_s",
            ]
        ]
        .mean()
        .rename(columns={"arrival_rmse_s": "mean_replication_arrival_rmse_s"})
        .reset_index()
        .to_dict("records"),
    }
    fitted = ROOT / "configs/experiments/301.yaml"
    fitted.parent.mkdir(parents=True, exist_ok=True)
    fitted.write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "route_id": protocol["route"],
                "params": selection["params"],
                "provenance": {
                    "selection": "minimum training distance",
                    "minimum_df": protocol["minimum_df"],
                    "reference_registry_sha256": protocol["reference_registry_sha256"],
                    "training_snapshot_sha256": protocol["training_snapshot_sha256"],
                    "protocol_sha256": sha256(protocol_path),
                    "source_model_sha256": selection["candidate_sha256"],
                    "best_value": selection["best_value"],
                    "model_hashes": {
                        name: sha256(ROOT / protocol["reference_registry"] / name)
                        for name in ["global.yaml", "groups.yaml"]
                    },
                },
            },
            sort_keys=False,
        )
    )
    published["published_model"] = {
        "path": str(fitted.relative_to(ROOT)),
        "sha256": sha256(fitted),
    }
    target = ROOT / "docs/benchmarks/tail-301.json"
    replications = ROOT / "docs/benchmarks/tail-301-replications.csv"
    scores.to_csv(replications, index=False)
    published["replications_sha256"] = sha256(replications)
    target.write_text(
        json.dumps(published, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    )
    names = {"des": "DES 301"}
    figure, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    for variant, color in [("des", "#1676a3")]:
        original = scores.loc[
            scores.cohort.eq("original30")
            & scores.day.eq(protocol["stress_day"])
            & scores.variant.eq(variant)
        ].sort_values("seed")
        axes[0].plot(
            original.seed,
            original.max_eta_s / 60,
            "o-",
            ms=3,
            color=color,
            label=names[variant],
        )
        stress = scores.loc[
            scores.cohort.eq("stress") & scores.variant.eq(variant)
        ].sort_values("seed")
        running = stress.arrival_mae_s.expanding().mean() / 60
        axes[1].plot(
            np.arange(1, len(stress) + 1), running, color=color, label=names[variant]
        )
    axes[0].set(
        xlabel="Ziarno powtórzenia",
        ylabel="Maksimum dodatniego szumu odcinka [min]",
        title="6 listopada: 30 powtórzeń",
    )
    axes[1].set(
        xlabel="Liczba dodatkowych powtórzeń",
        ylabel="Narastająca średnia MAE względem GPS [min]",
        title="6 listopada: 1000 nowych ziaren",
    )
    for ax in axes:
        ax.grid(alpha=0.25)
        ax.legend(fontsize=9)
    figure.tight_layout()
    figure.savefig(ROOT / "docs/figures/network-experiments/tail-301.png", dpi=180)
    plt.close(figure)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
