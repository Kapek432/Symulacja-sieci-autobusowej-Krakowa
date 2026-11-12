"""Odtwarza wykresy przenoszenia opóźnień z zapisanej walidacji."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.validation.artifacts import completed_partition

PAIR = ["service_date", "trip_id", "prev_trip"]
DAYS = ("2026-10-06", "2026-10-08", "2026-10-14")
RESERVE_LABELS = ("<5", "5-<10", "10-<15", "≥15")
ARRIVAL_LABELS = ("<5 min", "5-<10 min", "≥10 min")
LATE_S = 120


def _read_partition(run, key, filename, columns):
    if not completed_partition(run, key):
        raise ValueError(f"Brak zweryfikowanej partycji {run.name}/{key}")
    return pd.read_parquet(run / "partitions" / key / filename, columns=columns)


def _frequency(rows, group):
    return (
        rows.assign(late=rows.dep_delay_s.ge(LATE_S))
        .groupby(group, observed=True)["late"]
        .agg(n="size", pct=lambda late: 100 * late.mean())
    )


def _gps_plot(city, output):
    columns = PAIR + ["route_id", "source", "reserve_s", "end_delay_s", "dep_delay_s"]
    loops = _read_partition(city, "blocks", "loops.parquet", columns)
    gps = loops.loc[loops.source.eq("observed") & loops.service_date.isin(DAYS)].copy()
    previous = _read_partition(city, "audit", "plan.parquet", PAIR[:2] + ["route_id"])
    previous = previous.drop_duplicates().rename(
        columns={"trip_id": "prev_trip", "route_id": "prev_route_id"}
    )
    gps = gps.merge(
        previous, on=["service_date", "prev_trip"], validate="many_to_one", how="left"
    )
    if gps.empty or gps.duplicated(PAIR).any() or gps.prev_route_id.isna().any():
        raise ValueError("Niepełna identyfikacja par GPS")
    gps["reserve"] = pd.cut(
        gps.reserve_s, [0, 300, 600, 900, np.inf], labels=RESERVE_LABELS, right=False
    )
    gps["arrival"] = pd.cut(
        gps.end_delay_s, [-np.inf, 300, 600, np.inf], labels=ARRIVAL_LABELS, right=False
    )
    without_704 = gps.loc[gps.route_id.ne("704") & gps.prev_route_id.ne("704")]
    print(f"GPS: {len(gps)} par, po wyłączeniu 704: {len(without_704)}")
    print(_frequency(without_704, ["arrival", "reserve"]).round(2))
    print(_frequency(gps, ["service_date", "arrival", "reserve"]).round(2))

    fig, (ax, counts_ax) = plt.subplots(
        2, 1, figsize=(8.5, 5.1), height_ratios=[3.5, 1], layout="constrained"
    )
    x = np.arange(len(RESERVE_LABELS))
    width = 0.25
    summary = _frequency(gps, ["arrival", "reserve"])
    for idx, label in enumerate(ARRIVAL_LABELS):
        rates = summary.loc[label].reindex(RESERVE_LABELS)
        bars = ax.bar(x + (idx - 1) * width, rates.pct, width, label=label)
        ax.bar_label(
            bars,
            labels=[
                f"{pct:.1f}%".replace(".", ",") if pd.notna(pct) else ""
                for pct in rates.pct
            ],
            padding=3,
            fontsize=8,
        )
    print(summary.round(2))
    ax.set(xticks=x, xticklabels=RESERVE_LABELS, xlabel="Planowana przerwa [min]")
    ax.set(
        ylabel="Następne odjazdy opóźnione o ≥2 min [%]",
        ylim=(0, 108),
        yticks=np.arange(0, 101, 20),
    )
    ax.legend(
        title="Opóźnienie przyjazdu poprzedniego kursu",
        loc="lower center",
        bbox_to_anchor=(0.5, 1.02),
        ncols=3,
    )
    counts = summary.n.unstack("reserve").reindex(
        index=ARRIVAL_LABELS, columns=RESERVE_LABELS
    )
    counts_ax.set_axis_off()
    counts_ax.set_title(
        "Liczba par w grupie według opóźnienia przyjazdu i planowanej przerwy",
        fontsize=9,
    )
    table = counts_ax.table(
        cellText=counts.fillna(0).astype(int).to_numpy(),
        rowLabels=ARRIVAL_LABELS,
        colLabels=[f"{label} min" for label in RESERVE_LABELS],
        cellLoc="center",
        bbox=(0.15, 0.03, 0.82, 0.88),
    )
    table.auto_set_font_size(False)
    table.set_fontsize(9)
    for (row, col), cell in table.get_celld().items():
        cell.set_edgecolor("#c6c6c6")
        if row == 0 or col == -1:
            cell.set_facecolor("#f0f0f0")
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(output / "zapas-gps.png", dpi=180)
    plt.close(fig)


def _des_plot(corridor, output):
    variants = {"m3": "DES z obiegami", "no_chains": "DES bez obiegów"}
    columns = PAIR + [
        "variant",
        "source",
        "replication",
        "reserve_s",
        "end_delay_s",
        "dep_delay_s",
    ]
    rows = _read_partition(corridor, "compare", "loops.parquet", columns)
    rows = rows.loc[rows.service_date.isin(DAYS) & rows.variant.isin(variants)]
    gps = rows.loc[rows.source.eq("observed") & rows.variant.eq("m3")]
    gps = gps.loc[gps.end_delay_s.ge(300)].assign(
        reserve=lambda data: np.where(data.reserve_s.lt(900), "<15", "≥15")
    )
    if gps.empty or gps.duplicated(PAIR).any():
        raise ValueError("Brak jednoznacznych par GPS na korytarzu")
    sim = (
        rows.loc[rows.source.eq("simulated")]
        .drop(columns=["reserve_s"])
        .merge(gps[PAIR + ["reserve"]], on=PAIR, validate="many_to_one")
    )
    seeds = sim.replication.unique()
    coverage = sim.groupby(["variant", "replication"]).size()
    if (
        len(seeds) != 10
        or len(coverage) != 2 * len(seeds)
        or not coverage.eq(len(gps)).all()
        or sim.duplicated(PAIR + ["variant", "replication"]).any()
    ):
        raise ValueError("Niezgodny zestaw par lub replikacji")
    gps_rates = _frequency(gps, "reserve")
    sim_rates = _frequency(sim, ["variant", "replication", "reserve"]).pct
    rates = sim_rates.groupby(["variant", "reserve"]).agg(["mean", "min", "max"])
    print("Korytarz GPS:", gps_rates.round(2), sep="\n")
    print("Korytarz DES:", rates.round(2), sep="\n")
    by_day = _frequency(sim, ["service_date", "variant", "replication", "reserve"]).pct
    print(
        "Korytarz wg doby:",
        _frequency(gps, ["service_date", "reserve"])
        .join(by_day.groupby(["service_date", "reserve", "variant"]).mean().unstack())
        .round(2),
        sep="\n",
    )

    labels = ["<15", "≥15"]
    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(8.5, 3.7), layout="constrained")
    ax.bar(x - 0.23, gps_rates.reindex(labels).pct, 0.23, label="GPS")
    for idx, (variant, label) in enumerate(variants.items()):
        means, low, high = rates.loc[variant].reindex(labels).to_numpy().T
        ax.bar(
            x + idx * 0.23,
            means,
            0.23,
            label=label,
            yerr=[means - low, high - means],
            capsize=3,
        )
    ax.set(
        xticks=x,
        xticklabels=[f"{label}\n({gps_rates.loc[label, 'n']} par)" for label in labels],
        xlabel="Planowana przerwa [min]",
        ylabel="Odjazdy opóźnione o ≥2 min [%]",
        ylim=(0, 40),
    )
    ax.set_title("Te same kursy: przyjazd w GPS opóźniony o co najmniej 5 min")
    ax.legend(ncols=3)
    ax.set_axisbelow(True)
    ax.grid(axis="y", alpha=0.25)
    fig.savefig(output / "zapas-gps-des.png", dpi=180)
    plt.close(fig)


def main():
    """Weryfikuje wskazane migawki i zapisuje dwa wykresy PNG."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--validation", type=Path, default=Path("data/processed/validation")
    )
    parser.add_argument(
        "--output", type=Path, default=Path("docs/figures/loop-propagation")
    )
    parser.add_argument(
        "--des-run", type=Path, help="Osobny przebieg DES po nowym dopasowaniu"
    )
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    _gps_plot(args.validation / "m4-city-reviewed-v1", args.output)
    _des_plot(args.des_run or args.validation / "m4-weekend-reviewed-v1", args.output)


if __name__ == "__main__":
    main()
