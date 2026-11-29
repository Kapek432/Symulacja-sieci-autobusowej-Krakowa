"""Rysuje schemat tras i wrażliwość czasów podróży dla Górki Narodowej."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator

from krakbus.viz.geo import to_xz
from tools.journeys.compare_gorka_offers import (
    CZYZYNY,
    DAYS,
    GORKA,
    MISTRZEJOWICE,
    PARK,
    _load,
    _patterns,
)

COLORS = {"przez_park": "#006b56", "do_czyzyn": "#4437a3"}
LABELS = {
    "przez_park": "Przez Park Wodny do Mistrzejowic",
    "do_czyzyn": "Przez Park Wodny do Czyżyn",
}
ANCHORS = (
    (GORKA, "Górka Narodowa P+R", (0, 11), "left"),
    ("A:9375", "Rondo Barei", (0, -15), "center"),
    (PARK, "Park Wodny", (11, 10), "right"),
    (MISTRZEJOWICE, "Mistrzejowice", (2, 12), "right"),
    (CZYZYNY, "Czyżyny Dworzec", (-7, -15), "right"),
)
ROADS = {"motorway", "primary", "secondary", "tertiary", "residential"}


def _background(ax, osm_path):
    elements = json.loads(osm_path.read_text())["elements"]
    lines = defaultdict(list)
    for element in elements:
        road = element.get("tags", {}).get("highway")
        if road in ROADS and element.get("geometry"):
            points = element["geometry"]
            x, y = to_xz([p["lat"] for p in points], [p["lon"] for p in points])
            lines[road].append(np.column_stack((x, y)) / 1000)
    for road, segments in lines.items():
        color = "#e2e6ed" if road == "residential" else "#b5bec9"
        ax.add_collection(LineCollection(segments, colors=color, linewidths=0.65))


def _map(bus, inputs, plan, output):
    day = DAYS[1]
    feeds = (
        _load(("A", bus))[1],
        _load(("MW", inputs / "gtfs-mobilis-20261114.zip"))[1],
    )
    trips = tuple(
        trip for feed in feeds for trip in feed.trips if trip.service_date == day
    )
    stops = {sid: stop for feed in feeds for sid, stop in feed.stops.items()}
    seams = pd.read_csv(plan / "seams.csv").set_index("segment")
    patterns = _patterns(
        trips, seams.loc["seam-out", "time_s"], seams.loc["seam-in", "time_s"]
    )

    def point(sid):
        stop = stops[sid]
        x, y = to_xz(stop.lat, stop.lon)
        return np.array([x, y]) / 1000

    figures, ax = plt.subplots(figsize=(8.55, 4.65))
    figures.subplots_adjust(left=0.035, right=0.975, top=0.88, bottom=0.10)
    ax.set_facecolor("#f8fafc")
    _background(ax, inputs / "piesze-20261115/osm.json")
    visible = []
    for variant, (outbound, _) in patterns.items():
        xy = np.stack([point(v.stop_id) for v in outbound])
        visible.extend(xy)
        ax.plot(*xy.T, color="white", lw=6, zorder=2, solid_capstyle="round")
    for variant, (outbound, _) in patterns.items():
        xy = np.stack([point(v.stop_id) for v in outbound])
        dashed = (0, (2.7, 1.6)) if variant == "do_czyzyn" else "-"
        ax.plot(
            *xy.T,
            color=COLORS[variant],
            lw=3.1,
            ls=dashed,
            zorder=3,
            solid_capstyle="round",
        )
        ax.scatter(
            *xy.T,
            s=12,
            edgecolors=COLORS[variant],
            facecolors="white",
            linewidths=0.8,
            zorder=4,
        )
    for sid, title, offset, align in ANCHORS:
        xy = point(sid)
        ax.scatter(
            *xy, s=32, facecolors="white", edgecolors="#17273a", lw=1.3, zorder=5
        )
        ax.annotate(
            title,
            xy,
            xytext=offset,
            textcoords="offset points",
            ha=align,
            va="center",
            fontsize=10,
            fontweight="semibold",
            color="#132437",
            zorder=6,
            bbox={
                "boxstyle": "round,pad=0.23",
                "fc": "#ffffff",
                "ec": "none",
                "alpha": 0.94,
            },
        )

    xx, yy = np.stack(visible).T
    ax.set(
        xlim=(xx.min() - 0.36, xx.max() + 0.45),
        ylim=(yy.min() - 0.45, yy.max() + 0.55),
        aspect="equal",
        xticks=[],
        yticks=[],
    )
    for spine in ax.spines.values():
        spine.set_color("#cbd3dd")
    west, east = ax.get_xlim()
    south, north = ax.get_ylim()
    ax.plot([west + 0.16, west + 0.66], [south + 0.17] * 2, color="#273747", lw=2)
    ax.text(
        west + 0.41, south + 0.24, "500 m", ha="center", fontsize=8.5, color="#273747"
    )
    ax.annotate(
        "N",
        (east - 0.18, north - 0.44),
        (east - 0.18, north - 0.12),
        ha="center",
        fontsize=9,
        arrowprops={"arrowstyle": "<-", "color": "#273747"},
    )
    figures.legend(
        handles=[
            Line2D(
                [0],
                [0],
                color=color,
                lw=2.8,
                linestyle="--" if name == "do_czyzyn" else "-",
                label=LABELS[name],
            )
            for name, color in COLORS.items()
        ],
        loc="upper center",
        ncol=2,
        frameon=False,
        fontsize=10.5,
        bbox_to_anchor=(0.5, 0.975),
    )
    figures.text(
        0.5,
        0.035,
        "Kierunek od Górki Narodowej. Schemat łączy obsługiwane słupki. Podkład © OpenStreetMap contributors.",
        ha="center",
        fontsize=8.5,
        color="#394b5c",
    )
    figures.savefig(output / "gorka-trasy.pdf", metadata={"CreationDate": None})
    plt.close(figures)


def _chart(summary, output):
    frame = pd.read_csv(summary, dtype={"donor": str})
    frame = frame[frame.scope.eq("weekend") & frame.variant.isin(COLORS)]
    relation_names = (
        ("Górka Narodowa P+R", "Park Wodny", "Górka P+R → Park Wodny"),
        ("Park Wodny", "Górka Narodowa P+R", "Park Wodny → Górka P+R"),
        ("Górka Narodowa P+R", "Czyżyny Dworzec", "Górka P+R → Czyżyny Dworzec"),
        ("Czyżyny Dworzec", "Górka Narodowa P+R", "Czyżyny Dworzec → Górka P+R"),
    )
    fig, axes = plt.subplots(2, 2, figsize=(8.4, 5.25), sharex=True, sharey=True)
    for ax, (origin, dest, title) in zip(axes.flat, relation_names, strict=True):
        relation = frame[frame.origin.eq(origin) & frame.destination.eq(dest)]
        for variant, color in COLORS.items():
            rows = relation[relation.variant.eq(variant)]
            gains = rows.pivot(
                index="offset_min", columns="donor", values="paired_mean_gain_min"
            )
            if list(gains.index) != [-5, 0, 5] or set(gains.columns) != {"128", "139"}:
                raise ValueError(
                    f"Brak wyników wszystkich odjazdów lub parametrów dla {title}"
                )
            ax.fill_between(
                gains.index,
                gains.min(axis=1),
                gains.max(axis=1),
                color=color,
                alpha=0.13,
                linewidth=0,
            )
            ax.plot(gains.index, gains["128"], color=color, lw=2, marker="o", ms=4)
            ax.plot(
                gains.index,
                gains["139"],
                color=color,
                lw=1.35,
                ls="--",
                marker="o",
                ms=3,
                markerfacecolor="white",
            )
        ax.set_title(
            title,
            fontsize=11,
            loc="left",
            fontweight="semibold",
            pad=8,
            color="#17273a",
        )
        ax.set_xticks([-5, 0, 5], ["−5", "0", "+5"])
        ax.yaxis.set_major_locator(MultipleLocator(2))
        ax.grid(axis="y", color="#e0e5ee", lw=0.7)
        ax.set_axisbelow(True)
        ax.axhline(0, lw=0.8, color="#718196")
        ax.spines[["top", "right"]].set_visible(False)
        ax.spines[["left", "bottom"]].set_color("#a9b5c5")
        ax.tick_params(color="#a9b5c5", labelcolor="#273747")
    axes[0, 0].set_ylim(bottom=-0.4)
    fig.subplots_adjust(
        left=0.10, right=0.98, top=0.825, bottom=0.13, hspace=0.43, wspace=0.16
    )
    fig.supxlabel(
        "Przesunięcie wszystkich odjazdów nowej linii (min)",
        y=0.027,
        fontsize=10.5,
        color="#273747",
    )
    fig.supylabel(
        "Średnia oszczędność czasu względem bazy (min)",
        x=0.012,
        fontsize=10.5,
        color="#273747",
    )
    for y, handles in [
        (
            0.99,
            [
                Line2D([0], [0], color=color, lw=2.5, label=LABELS[name])
                for name, color in COLORS.items()
            ],
        ),
        (
            0.927,
            [
                Line2D(
                    [0],
                    [0],
                    color="#273747",
                    lw=1.5,
                    ls=style,
                    label=f"Parametry linii {donor}",
                )
                for donor, style in (("128", "-"), ("139", "--"))
            ],
        ),
    ]:
        fig.legend(
            handles=handles,
            loc="upper center",
            bbox_to_anchor=(0.5, y),
            ncol=2,
            frameon=False,
            fontsize=9.8,
        )
    fig.savefig(output / "gorka-czasy.pdf", metadata={"CreationDate": None})
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bus", type=Path, required=True)
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    _map(args.bus, args.inputs, args.plan, args.output)
    if args.summary is not None:
        _chart(args.summary, args.output)


if __name__ == "__main__":
    main()
