"""Publikuje kontrolę samej reguły startu bez mieszania jej z wynikiem refitu."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.artifacts import completed_partition

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "data/processed/scheduled-start-refit-v1/start-rule-controls"


def main():
    source = RUN / "summary.json"
    result = json.loads(source.read_text())
    frames, starts = [], []
    for day in result["days"]:
        if not completed_partition(RUN, day):
            raise ValueError("Nieukończona doba " + day)
        frames.append(pd.read_parquet(RUN / "partitions" / day / "scores.parquet"))
        starts.append(pd.read_parquet(RUN / "partitions" / day / "starts.parquet"))
    scores = pd.concat(frames, ignore_index=True)
    city = scores.loc[scores.route.eq("__city__")]
    daily = city.groupby(["day", "variant"]).mean(numeric_only=True).reset_index()
    maes = daily.pivot(index="day", columns="variant", values="mae_s")
    counts = daily.loc[daily.variant.eq("gps")].set_index("day").n.reindex(maes.index)
    old = json.loads((ROOT / "docs/benchmarks/m6-model-comparison.json").read_text())
    if result["arrivals"] != old["arrivals"] or not np.isclose(
        result["models"]["legacy"]["mae_s"],
        old["models"]["full"]["mae_s"],
        rtol=0,
        atol=1e-6,
    ):
        raise ValueError("Kontrola nie odtwarza historycznego punktu odniesienia")
    bootstrap = np.random.default_rng(20261111).integers(
        len(maes), size=(5000, len(maes))
    )
    delta = (maes.rule_only - maes.schedule).to_numpy()
    weights = counts.to_numpy()
    ci = np.quantile(
        np.average(delta[bootstrap], weights=weights[bootstrap], axis=1), [0.025, 0.975]
    )
    starts = pd.concat(starts, ignore_index=True)
    assert starts.loc[starts.variant.eq("rule_only"), "n_early"].eq(0).all()
    result.update(
        source_summary_sha256=sha256(source),
        mae_by_day_s=maes.to_dict(orient="index"),
        arrivals_by_day=counts.astype(int).to_dict(),
        delta_rule_only_vs_schedule_mae_s=float(np.average(delta, weights=weights)),
        delta_vs_schedule_ci95_days_s=ci.tolist(),
        start_counts=starts.groupby("variant")[
            ["n_starts", "n_early", "n_early_over60"]
        ]
        .sum()
        .to_dict(orient="index"),
    )
    benchmark = ROOT / "docs/benchmarks/scheduled-start-controls.json"
    benchmark.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")
    fig, (left, right) = plt.subplots(1, 2, figsize=(11, 4.5), layout="constrained")
    names = ["Rozkład", "DES: dawna reguła", "DES: czekanie na początku"]
    variants = ["schedule", "legacy", "rule_only"]
    values = [result["models"][v]["mae_s"] for v in variants]
    bars = left.barh(names, values, color=["#8a8f98", "#b56825", "#16648c"])
    left.bar_label(bars, labels=[f"{v:.1f} s" for v in values], padding=4)
    left.set_xlim(0, 365)
    left.invert_yaxis()
    left.set_xlabel("Średni błąd bezwzględny przyjazdu [s]")
    left.set_title("Te same stare parametry DES")
    left.grid(axis="x", alpha=0.2)
    diffs = maes.rule_only - maes.legacy
    right.scatter(
        diffs.to_numpy(),
        [f"{d[8:10]}.{d[5:7]}" for d in diffs.index],
        s=55,
        color="#16648c",
    )
    for y, value in enumerate(diffs):
        right.annotate(
            f"{value:+.1f} s",
            (value, y),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=9,
        )
    right.invert_yaxis()
    right.axvline(0, color="#777777", linewidth=1)
    right.set_xlim(min(diffs) - 5, 2)
    right.set_xlabel("Zmiana MAE po dodaniu czekania [s]")
    right.set_title("Ujemna wartość oznacza mniejszy błąd")
    right.grid(axis="x", alpha=0.2)
    fig.suptitle(
        "Wpływ czekania do rozkładowego początku kursu\n704 844 przyjazdy, pięć dni oceny, bez ponownego dopasowania",
        fontsize=12,
    )
    fig.savefig(ROOT / "docs/figures/m6/start-rule-controls.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
