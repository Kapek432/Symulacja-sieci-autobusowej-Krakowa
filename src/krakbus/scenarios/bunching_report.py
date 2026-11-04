"""Kompletność, wykresy i odtwarzalny materiał spotkania dla M5 #35."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.scenarios.bunching_metrics import summarize_bunching
from krakbus.validation.artifacts import completed_partition, write_partition


def _figures(tables, target, identity):
    summary = tables["summary"]
    fig, axes = plt.subplots(2, 3, figsize=(14, 7), layout="constrained")
    for i, panel in enumerate(["corridor", "dense"]):
        for j, metric in enumerate(["cv_h", "close_fraction", "rejected"]):
            ax = axes[i, j]
            for scope, group in summary.loc[
                summary.panel.eq(panel) & summary.metric.eq(metric)
            ].groupby("scope"):
                group = group.loc[group.value.notna()].sort_values("gamma")
                ax.plot(group.gamma, group.value, "o-", label=scope)
                if group.ci_low.notna().all():
                    ax.fill_between(
                        group.gamma, group.ci_low, group.ci_high, alpha=0.18
                    )
            ax.axvspan(
                0, identity["settings"]["m3_gamma_high"], color="grey", alpha=0.1
            )
            if metric != "rejected":
                complete = summary.loc[
                    summary.panel.eq(panel)
                    & summary.metric.eq(metric)
                    & summary.value.notna()
                ]
                upper = float(complete.gamma.max())
                ax.set_xlim(-max(upper * 0.05, 0.00005), max(upper * 1.05, 0.001))
            ax.set(
                xlabel="Gamma (dimensionless)",
                ylabel="CV of headways"
                if metric == "cv_h"
                else (
                    "Fraction outside model domain"
                    if metric == "rejected"
                    else "Fraction with h < planned median / 4"
                ),
                title=f"{panel}: {metric}",
            )
            ax.grid(alpha=0.2)
            ax.legend(title="Interaction scope")
    uncertainty = (
        "Paired-replication 95% CI"
        if identity["mode"] == "full"
        else "Smoke N=1: no CI"
    )
    fig.suptitle(
        f"Bus interactions - conditional SimPy experiment | {uncertainty}\n"
        "Left/middle: complete variants only, zoomed gamma axis. Right: domain failures. Grey: M3 search range."
    )
    fig.savefig(target / "bunching-gamma.png", dpi=160)
    fig.savefig(target / "bunching-gamma.pdf")
    plt.close(fig)


def _demo(output, target, identity):
    day = identity["days"][0]
    events = pd.read_parquet(
        output / "partitions" / f"{day}-dense-0000" / "demo.parquet"
    )
    baseline = events.loc[events.gamma.eq(0)].copy()
    start, end = identity["settings"]["demo_window_s"]
    # Jedna fizyczna ścieżka przystanków, wybrana po liczbie kursów w planie.
    # Dzięki temu indeks przystanku ma to samo znaczenie na każdej trajektorii.
    candidates = []
    for trip, group in baseline.groupby("trip_id", sort=True):
        if start <= group.arr_s.iloc[0] < end:
            candidates.append((tuple(group.stop_id), str(trip)))
    if not candidates:
        raise ValueError("brak kursów pokazu w zamrożonym oknie")
    patterns = {
        pattern: sum(p == pattern for p, _ in candidates) for pattern, _ in candidates
    }
    pattern = min(patterns, key=lambda p: (-patterns[p], p))
    trips = {trip for p, trip in candidates if p == pattern}
    paths = {}
    for gamma in identity["settings"]["demo_gammas"]:
        paths[gamma] = [
            group.sort_values("stop_sequence", key=lambda x: x.astype(int))
            for _, group in events.loc[
                events.gamma.eq(gamma) & events.trip_id.isin(trips)
            ].groupby("trip_id", sort=True)
        ]
    selection = {
        "day": day,
        "replication": 0,
        "panel": "dense",
        "scope": "route",
        "trip_ids": sorted(trips),
        "stop_ids": list(pattern),
        "window_s": [start, end],
        "selection": "most frequent planned stop pattern among trips starting in fixed window; lexicographic tie break",
    }
    (target / "demo-selection.json").write_text(json.dumps(selection, indent=2) + "\n")
    fig, axes = plt.subplots(
        1, 3, figsize=(12, 5), sharex=True, sharey=True, layout="constrained"
    )
    gammas = identity["settings"]["demo_gammas"]
    for ax, gamma in zip(axes, gammas):
        if not paths[gamma]:
            ax.text(
                0.5, 0.5, "Outside model domain", transform=ax.transAxes, ha="center"
            )
        for group in paths[gamma]:
            y = np.arange(len(group))
            ax.plot((group.arr_s - start) / 60, y, color="grey", alpha=0.25, lw=0.6)
            ax.plot((group.arr_clock_s - start) / 60, y, lw=1)
        ax.set(
            xlim=(0, (end - start) / 60),
            ylim=(0, len(pattern) - 1),
            xlabel="Minutes after 07:00",
            title=f"Gamma = {gamma:g}",
        )
        ax.grid(alpha=0.2)
    axes[0].set_ylabel("Stop position on one fixed 179 route pattern")
    fig.suptitle(
        f"179, {day}, replication 0, scope=route\nGrey: timetable; colour: simulation. Schematic Marey, not a geographic map."
    )
    fig.savefig(target / "demo-marey.png", dpi=150)
    fig.savefig(target / "demo-marey.pdf")
    plt.close(fig)
    fig, axes = plt.subplots(
        1, 3, figsize=(12, 5), sharex=True, sharey=True, layout="constrained"
    )
    artists = []
    for ax, gamma in zip(axes, gammas):
        for group in paths[gamma]:
            ax.plot(
                (group.arr_s - start) / 60,
                np.arange(len(group)),
                color="grey",
                alpha=0.2,
                lw=0.6,
            )
        ax.set(
            xlim=(0, (end - start) / 60),
            ylim=(0, len(pattern) - 1),
            xlabel="Minutes after 07:00",
            title=f"Gamma = {gamma:g}",
        )
        if not paths[gamma]:
            ax.text(
                0.5, 0.5, "Outside model domain", transform=ax.transAxes, ha="center"
            )
        cursor = ax.axvline(0, color="black", alpha=0.4)
        lines = [ax.plot([], [], lw=1)[0] for _ in paths[gamma]]
        dots = ax.scatter([], [], s=20)
        artists.append((cursor, lines, dots))
    axes[0].set_ylabel("Stop position on fixed 179 pattern")
    title = fig.suptitle("")

    def update(second):
        title.set_text(
            f"179 | {day} | common clock 07:{int((second - start) // 60):02d} | schematic, conditional simulation"
        )
        x = (second - start) / 60
        for gamma, (cursor, lines, dots) in zip(gammas, artists):
            cursor.set_xdata([x, x])
            points = []
            for group, line in zip(paths[gamma], lines):
                times = group.arr_clock_s.to_numpy(float)
                positions = np.arange(len(group), dtype=float)
                visible = times <= second
                line.set_data((times[visible] - start) / 60, positions[visible])
                if times[0] <= second <= times[-1]:
                    # Czas postoju jest jawny; interpolacja dotyczy wyłącznie jazdy.
                    j = int(np.searchsorted(times, second, side="right") - 1)
                    pos = float(j)
                    if j < len(group) - 1 and second > group.dep_clock_s.iloc[j]:
                        pos += (second - group.dep_clock_s.iloc[j]) / (
                            times[j + 1] - group.dep_clock_s.iloc[j]
                        )
                    points.append((x, pos))
            dots.set_offsets(np.array(points).reshape(-1, 2))
        return []

    animation = FuncAnimation(
        fig, update, frames=np.linspace(start, end - 1, 61), interval=100, blit=False
    )
    animation.save(target / "demo-marey.gif", writer=PillowWriter(fps=10), dpi=90)
    plt.close(fig)


def report_bunching(output):
    """Weryfikuje pełną siatkę i zapisuje raport oraz materiał pokazu.

    Args:
        output: Katalog zakończonego smoke albo full runnera #35.

    Returns:
        Słownik kontroli kompletności z SHA przebiegu i liczbą wariantów.

    Raises:
        ValueError: Audit, brak partycji, inny kod, niepełne lub wadliwe wyniki.
    """
    output = Path(output)
    identity = json.loads((output / "run.json").read_text())["identity"]
    if identity["mode"] not in {"smoke", "full"}:
        raise ValueError("raport wymaga smoke lub full")
    for path, digest in identity["code"].items():
        if sha256(ROOT / path) != digest:
            raise ValueError("kod inny niż obliczeń")
    expected_keys = (
        ["inputs"]
        + [
            f"cohort-{day}-{panel}"
            for day in identity["days"]
            for panel in ["corridor", "dense"]
        ]
        + [
            f"forcing-{day}-{rep:04d}"
            for day in identity["days"]
            for rep in range(identity["replications_used"])
        ]
        + [
            f"{day}-{panel}-{rep:04d}"
            for day in identity["days"]
            for panel in ["corridor", "dense"]
            for rep in range(identity["replications_used"])
        ]
    )
    if not all(completed_partition(output, key) for key in expected_keys):
        raise ValueError("brak kompletnych partycji #35")
    parts = [
        output / "partitions" / key
        for key in expected_keys
        if (output / "partitions" / key / "samples.parquet").exists()
    ]
    coverage = []
    for day in identity["days"]:
        for panel in ["corridor", "dense"]:
            cohort = pd.read_parquet(
                output / "partitions" / f"cohort-{day}-{panel}" / "cohort.parquet"
            )
            present = set(cohort.route_id.astype(str))
            expected_routes = set(
                identity["settings"]["routes"]
                if panel == "corridor"
                else [identity["settings"]["dense_route"]]
            )
            if present != expected_routes:
                raise ValueError("kohorta nie pokrywa wszystkich linii panelu")
            for route, group in cohort.groupby("route_id"):
                counts = group.groupby("group").size()
                coverage.append(
                    {
                        "service_date": day,
                        "panel": panel,
                        "route_id": str(route),
                        "n_events": len(group),
                        "n_groups": len(counts),
                        "min_events_in_group": int(counts.min()),
                        "max_events_in_group": int(counts.max()),
                    }
                )
    samples = pd.concat(
        [pd.read_parquet(p / "samples.parquet") for p in parts], ignore_index=True
    )
    audits = pd.concat(
        [pd.read_parquet(p / "audit.parquet") for p in parts], ignore_index=True
    )
    expected = (
        len(identity["days"])
        * 2
        * identity["replications_used"]
        * len(identity["settings"]["scopes"])
        * len(identity["settings"]["gammas"])
    )
    if (
        len(samples) != expected
        or len(audits) != expected
        or samples.loc[samples.rejected.eq(0), "n_pairs"].le(0).any()
    ):
        raise ValueError("niezgodna liczba realizacji lub par")
    baseline = audits.loc[audits.gamma.eq(0), "baseline_max_difference_s"]
    if not np.isfinite(baseline).all() or baseline.max() > 1e-6:
        raise ValueError("niezgodny baseline C1")
    tables = summarize_bunching(samples, identity)
    tables["coverage"] = pd.DataFrame(coverage)
    checks = {
        "complete": True,
        "mode": identity["mode"],
        "full_n_complete": identity["mode"] == "full",
        "realizations": expected,
        "partitions_checked": len(expected_keys),
        "baseline_max_difference_s": float(baseline.max()),
        "max_delay_s": float(audits.max_delay_s.max()),
        "rejected_realizations": int(samples.rejected.sum()),
        "max_floor_fraction": float(audits.floor_fraction.max()),
        "run_sha256": sha256(output / "run.json"),
    }
    if not completed_partition(output, "analysis-v1"):
        write_partition(
            output,
            "analysis-v1",
            {f"{k}.parquet": v for k, v in tables.items()}
            | {"checks.parquet": pd.DataFrame([checks])},
        )
    else:
        for name, frame in tables.items():
            pd.testing.assert_frame_equal(
                frame,
                pd.read_parquet(output / "partitions/analysis-v1" / f"{name}.parquet"),
            )
    for name, frame in tables.items():
        frame.to_csv(output / f"{name}.csv", index=False)
    target = output / "reports"
    target.mkdir(exist_ok=True)
    _figures(tables, target, identity)
    _demo(output, target, identity)
    (target / "index.html").write_text(
        '<!doctype html><meta charset="utf-8"><title>M5 #35</title><h1>M5 #35: conditional bunching experiment</h1><p>Finite frozen days and model. Gamma > 0.1 is exploratory. Bands: 95% paired-replication CI. No claim of a physical critical point.</p><img width="100%" src="bunching-gamma.png"><img width="100%" src="demo-marey.png"><img width="100%" src="demo-marey.gif">'
        + tables["summary"].to_html(index=False)
    )
    (output / "checks.json").write_text(json.dumps(checks, indent=2) + "\n")
    return checks


def main():
    """Tworzy zweryfikowany raport #35 z gotowego uruchomienia."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report_bunching(args.output)


if __name__ == "__main__":
    main()
