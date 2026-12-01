"""Zapisuje sprawdzone agregaty i wykres ukończonego dopasowania DES."""

import json
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.artifacts import completed_partition

ROOT = Path(__file__).resolve().parents[2]
RUN = ROOT / "data/processed/scheduled-start-refit-v1/model-comparison-v1"
PUBLISHED = ("schedule", "refit", "no_u", "ar", "empirical", "gps")


def main():
    source = RUN / "summary.json"
    result = json.loads(source.read_text())
    # Publikujemy wyłącznie aktualnie dopasowane warianty i modele odniesienia.
    result["models"] = {
        name: {
            key: value
            for key, value in result["models"][name].items()
            if "rule_only" not in key
        }
        for name in PUBLISHED
    }
    result["identity"].pop("control_identity", None)
    result["mae_by_day_s"] = {
        day: {key: value for key, value in values.items() if key in PUBLISHED}
        for day, values in result["mae_by_day_s"].items()
    }
    result["note"] = (
        "Current fitted DES and reference models on identical observations. Five-day bootstrap is descriptive; calibration uses training days only."
    )
    starts = []
    for day in result["days"]:
        if not completed_partition(RUN, day):
            raise ValueError("Nieukończona ocena " + day)
        starts.append(pd.read_parquet(RUN / "partitions" / day / "starts.parquet"))
    counts = (
        pd.concat(starts)
        .loc[lambda d: d.variant.isin(PUBLISHED)]
        .groupby("variant")[["n_starts", "n_early"]]
        .sum()
    )
    if not counts.loc[["refit", "no_u"], "n_early"].eq(0).all():
        raise ValueError("Przedwczesne początki kursów")
    result.update(
        source_summary_sha256=sha256(source),
        start_counts=counts.to_dict(orient="index"),
    )
    (ROOT / "docs/benchmarks/scheduled-refit-models.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    )
    routes = pd.read_csv(RUN / "routes.csv", dtype={"route": str})
    routes = routes.loc[routes.variant.isin(PUBLISHED)].copy()
    routes.to_csv(
        ROOT / "docs/benchmarks/scheduled-refit-models-routes.csv", index=False
    )
    variants = ["schedule", "refit", "no_u", "ar", "empirical"]
    names = [
        "Rozkład",
        "Pełny DES",
        "DES: bez wspólnych zakłóceń",
        "AR",
        "Empiryczny",
    ]
    colors = [
        "#888888",
        "#16648c",
        "#5297a3",
        "#8057a0",
        "#8b6251",
    ]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7), layout="constrained")
    for ax, metric, label in zip(
        axes,
        ["mae_s", "mean_daily_p90_abs_schedule_s"],
        [
            "Średni błąd przyjazdu względem GPS [s]",
            "Średni dobowy 90. percentyl odchylenia od planu [s]",
        ],
    ):
        values = [result["models"][v][metric] for v in variants]
        bars = ax.barh(names, values, color=colors)
        ax.bar_label(bars, labels=[f"{v:.1f}" for v in values], padding=4, fontsize=9)
        ax.invert_yaxis()
        limit = max(values)
        if metric.startswith("mean_daily"):
            gps = result["models"]["gps"][metric]
            ax.axvline(gps, color="#333333", linestyle="--", label=f"GPS: {gps:.1f} s")
            ax.legend(loc="lower right")
            limit = max(limit, gps)
        ax.set_xlim(0, limit * 1.18)
        ax.set_xlabel(label)
        ax.grid(axis="x", alpha=0.2)
    axes[0].set_title("Mniejszy błąd jest lepszy")
    axes[1].set_title("Duże odchylenia: porównanie z GPS")
    fig.suptitle(
        "Porównanie modeli na tych samych przyjazdach\n28-30.10 i 3-4.11.2026, 704 844 obserwacje",
        fontsize=12,
    )
    fig.savefig(ROOT / "docs/figures/network-experiments/scheduled-refit-models.png", dpi=180)
    plt.close(fig)


if __name__ == "__main__":
    main()
