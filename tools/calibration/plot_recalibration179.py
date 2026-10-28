"""Rysuje uczciwe porównanie mediany i ogona na nowym dniu valid 179."""

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def plot(summary: Path, output: Path) -> None:
    """Rysuje statystyki 26.10 z odchyleniem Monte Carlo dla 10 replikacji.

    Args:
        summary: Pełne podsumowanie niezmiennego audytu obu modeli.
        output: Ścieżka wynikowego obrazu PNG.
    """
    data = json.loads(summary.read_text())
    cohort = "valid_new"
    observed = data["observed"][cohort]["delay_quantiles_s"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.4), layout="constrained")
    colors = ["#4b5563", "#2677b5", "#d47719"]
    labels = ["Obserwacje", "Punkt\nodniesienia", "Nowe\ndopasowanie"]
    for ax, (quantile, title) in zip(
        axes, [("0.5", "Mediana"), ("0.95", "Kwantyl 0,95")]
    ):
        values, errors = [observed[quantile]], [0]
        for variant in ["baseline", "fitted"]:
            draws = [
                row["distribution"]["delay_quantiles_s"][quantile]
                for row in data["replications"]
                if row["cohort"] == cohort and row["variant"] == variant
            ]
            values.append(float(np.mean(draws)))
            errors.append(float(np.std(draws, ddof=1)))
        ax.bar(range(3), values, color=colors, width=0.62)
        ax.errorbar(
            [1, 2], values[1:], yerr=errors[1:], fmt="none", color="black", capsize=6
        )
        for i, (value, error) in enumerate(zip(values, errors)):
            ax.text(
                i,
                value + error + 12,
                f"{value:.1f} s".replace(".", ","),
                ha="center",
                fontsize=12,
            )
        ax.set(
            xticks=range(3), xticklabels=labels, ylabel="Opóźnienie [s]", title=title
        )
        ax.set_ylim(0, max(v + e for v, e in zip(values, errors)) * 1.2)
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=11)
    fig.suptitle("Linia 179 - nowy dzień oceny: 26.10.2026", fontsize=17)
    fig.supxlabel(
        "5217 dobrych przyjazdów. Symulacja: średnia z 10 replikacji; kreski: odchylenie Monte Carlo.\n"
        "Kreski nie są przedziałami ufności parametrów ani oceną niepewności między dniami.",
        fontsize=10,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    plot(args.summary, args.output)
