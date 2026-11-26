"""Rysuje odsetek opóźnionych odjazdów w parach kursów z GPS na CALIB."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import verify_snapshot
from krakbus.config import ROOT

RESERVES = ["0-<5", "5-<10", "10-<15", "15+"]
DELAYS = ["<5", "5-<10", "10+"]


def render(snapshot, output):
    """Zapisuje wykres z odsetkami i liczebnościami dla obu zakresów linii."""
    verify_snapshot(snapshot)
    daily = pd.read_parquet(snapshot / "gps-propagation-daily.parquet")
    matched = daily.loc[daily.require_same_vehicle]
    summary = matched.groupby(
        ["scope", "reserve_bin_min", "end_delay_bin_min"], observed=True, as_index=False
    )[["n_pairs", "n_delayed"]].sum()
    summary["percent"] = 100 * summary.n_delayed / summary.n_pairs
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.7), layout="constrained", sharey=True)
    for ax, scope, title in zip(
        axes, ["all", "without_704"], ["Wszystkie linie", "Bez linii 704"]
    ):
        panel = summary.loc[summary.scope.eq(scope)]
        rates = panel.pivot(
            index="end_delay_bin_min", columns="reserve_bin_min", values="percent"
        ).reindex(index=DELAYS, columns=RESERVES)
        counts = panel.pivot(
            index="end_delay_bin_min", columns="reserve_bin_min", values="n_pairs"
        ).reindex_like(rates)
        scale = ax.imshow(
            rates.to_numpy(dtype=float), cmap="Blues", vmin=0, vmax=100, aspect="auto"
        )
        for row, col in np.ndindex(rates.shape):
            value = rates.iloc[row, col]
            label = (
                f"{value:.1f}%\nn = {counts.iloc[row, col]:,.0f}".replace(
                    ",", " "
                ).replace(".", ",")
                if np.isfinite(value)
                else "Brak par"
            )
            ax.text(
                col,
                row,
                label,
                ha="center",
                va="center",
                color="white" if value > 55 else "#142032",
            )
        ax.set_title(title)
        ax.set_xticks(range(4), RESERVES)
        ax.set_yticks(range(3), DELAYS)
        ax.set_xlabel("Planowana przerwa [min]")
    axes[0].set_ylabel("Opóźnienie przyjazdu poprzedniego kursu [min]")
    fig.suptitle(
        "Odjazdy opóźnione o co najmniej 2 minuty\nGPS, 19 dób CALIB, ten sam pojazd w parze"
    )
    fig.colorbar(scale, ax=axes, label="Odsetek odjazdów [%]", shrink=0.8)
    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / "gps-propagation-calib.png", dpi=180)
    plt.close(fig)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--snapshot", type=Path, default=ROOT / "data/processed/final-v1/baselines"
    )
    parser.add_argument("--output", type=Path, default=ROOT / "docs/figures/final-v1")
    args = parser.parse_args()
    render(args.snapshot, args.output)
