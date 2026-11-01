"""Agregacja siatki i wizualizacje warunkowego zasięgu M5."""

import json
from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import verify_snapshot
from krakbus.validation.artifacts import completed_partition, write_partition

GROUPS = [
    "scope",
    "source",
    "factor",
    "amplitude_s",
    "threshold_s",
    "metric",
    "contrast",
]


def summarize_grid(metrics, raw):
    """Uśrednia dni równo i bootstrapuje całe sparowane replikacje siatki.

    Args:
        metrics: Tabela GROUPS oraz service_date/replication/value/n.
        raw: Projekt dni, N i ustawień bootstrapu.

    Returns:
        Podsumowania wartości i sąsiednich kontrastów mnożników z 95% CI.
        NaN dowolnego dnia/replikacji uniemożliwia pełne oszacowanie.

    Raises:
        ValueError: Duplikaty albo niekompletna siatka dni i replikacji.
    """
    if metrics.duplicated(GROUPS + ["service_date", "replication"]).any():
        raise ValueError("duplikat komórki")
    expected = pd.MultiIndex.from_product(
        [raw["days"], range(raw["replications"])], names=["service_date", "replication"]
    )
    bootstrap = raw["bootstrap"]
    draws = np.random.default_rng(bootstrap["seed"]).integers(
        0, raw["replications"], (bootstrap["resamples"], raw["replications"])
    )
    alpha = (1 - bootstrap["confidence"]) / 2
    summaries, vectors = [], {}

    def interval(values):
        if not np.isfinite(values).all():
            return np.nan, np.nan, np.nan
        low, high = np.quantile(values[draws].mean(axis=1), [alpha, 1 - alpha])
        return float(values.mean()), float(low), float(high)

    for key, part in metrics.groupby(GROUPS, sort=True, dropna=False):
        indexed = part.set_index(["service_date", "replication"])
        if set(indexed.index) != set(expected):
            raise ValueError("niekompletne dni/replikacje")
        array = (
            indexed.value.reindex(expected)
            .to_numpy()
            .reshape(len(raw["days"]), raw["replications"])
        )
        # np.mean celowo zachowuje NaN, zamiast przeważać pozostałe dni.
        values = array.mean(axis=0)
        value, low, high = interval(values)
        summaries.append(
            dict(zip(GROUPS, key))
            | {
                "value": value,
                "ci_low": low,
                "ci_high": high,
                "n_days": len(raw["days"]),
                "n_replications": raw["replications"],
            }
        )
        vectors[key] = values
    summary = pd.DataFrame(summaries)
    adjacent = []
    without_factor = [k for k in GROUPS if k != "factor"]
    for _, group in summary.groupby(without_factor, sort=True, dropna=False):
        ordered = group.sort_values("factor")
        for left, right in zip(
            ordered.iloc[:-1].itertuples(index=False),
            ordered.iloc[1:].itertuples(index=False),
        ):
            a, b = left._asdict(), right._asdict()
            difference = (
                vectors[tuple(b[k] for k in GROUPS)]
                - vectors[tuple(a[k] for k in GROUPS)]
            )
            effect, low, high = interval(difference)
            adjacent.append(
                {k: b[k] for k in without_factor}
                | {
                    "from_factor": a["factor"],
                    "to_factor": b["factor"],
                    "effect": effect,
                    "ci_low": low,
                    "ci_high": high,
                }
            )
    return summary, pd.DataFrame(adjacent)


def write_report(output: Path, raw):
    """Sprawdza partycje, zapisuje analizę i raport diagnostyczny siatki.

    Args:
        output: Katalog niezmiennego uruchomienia z run.json.
        raw: Ten sam projekt co zapisany w tożsamości uruchomienia.

    Returns:
        Ścieżka HTML z krzywymi i jawnym statusem bramki chronologii.

    Raises:
        ValueError: Inny protokół lub brak/uszkodzenie którejkolwiek partycji.
    """
    identity = json.loads((output / "run.json").read_text())["identity"]
    if identity["protocol"] != raw:
        raise ValueError("niezgodny protokół raportu")
    verify_snapshot(output / "partitions/inputs")
    frames, diagnostics = [], []
    for scope in raw["scopes"]:
        for source in raw["sources"]:
            for day in raw["days"]:
                for replication in range(raw["replications"]):
                    key = f"{scope}-{source['anchor_route']}-{day}-{replication:04d}"
                    if not completed_partition(output, key):
                        raise ValueError("niekompletna siatka partycji")
                    frames.append(
                        pd.read_parquet(output / f"partitions/{key}/metrics.parquet")
                    )
                    diagnostics.append(
                        pd.read_parquet(output / f"partitions/{key}/chronology.parquet")
                    )
    metrics = pd.concat(frames, ignore_index=True)
    diag = pd.concat(diagnostics, ignore_index=True)
    summary, adjacent = summarize_grid(metrics, raw)
    key = "analysis-v1"
    if not completed_partition(output, key):
        write_partition(
            output,
            key,
            {
                "metrics.parquet": metrics,
                "summary.parquet": summary,
                "adjacent.parquet": adjacent,
                "chronology.parquet": diag,
            },
        )
    else:
        # Nie zastępujemy istniejącej analizy nowymi obliczeniami.
        pd.testing.assert_frame_equal(
            summary, pd.read_parquet(output / f"partitions/{key}/summary.parquet")
        )
    reports = output / "reports"
    reports.mkdir(exist_ok=True)
    summary.to_csv(reports / "summary.csv", index=False)
    adjacent.to_csv(reports / "adjacent.csv", index=False)
    images = []
    primary = summary.loc[
        summary.metric.eq("affected_fraction")
        & summary.contrast.eq("shock")
        & summary.threshold_s.eq(raw["affected_threshold_s"])
    ]
    for (scope, source), part in primary.groupby(["scope", "source"]):
        fig, axes = plt.subplots(1, 2, figsize=(12, 4), constrained_layout=True)
        for amplitude, group in part.groupby("amplitude_s"):
            group = group.sort_values("factor")
            axes[0].plot(
                group.factor, 100 * group.value, marker="o", label=f"+{amplitude:g} s"
            )
            axes[0].fill_between(
                group.factor, 100 * group.ci_low, 100 * group.ci_high, alpha=0.12
            )
        axes[0].axvline(1, color="gray", linestyle=":")
        axes[0].set(
            xlabel="Mnożnik efektywnego zapasu",
            ylabel="Dotknięte kursy [%]",
            title=f"{scope}, źródło {source}: sparowany zasięg",
        )
        axes[0].legend()
        pivot = part.pivot(
            index="amplitude_s", columns="factor", values="value"
        ).sort_index()
        image = axes[1].imshow(100 * pivot.to_numpy(), aspect="auto", origin="lower")
        axes[1].set(
            xticks=range(len(pivot.columns)),
            xticklabels=[f"{x:g}" for x in pivot.columns],
            yticks=range(len(pivot.index)),
            yticklabels=[f"{x:g}" for x in pivot.index],
            xlabel="Mnożnik efektywnego zapasu",
            ylabel="Dodatkowe u [s]",
            title="Odsetek dotkniętych kursów",
        )
        fig.colorbar(image, ax=axes[1], label="Kursy [%]")
        filename = f"{scope}-{source}.png"
        fig.savefig(reports / filename, dpi=130)
        plt.close(fig)
        images.append(filename)
    negative = int(diag.negative_travel_count.sum())
    overlaps = int(diag.overlapping_trips.sum())
    gate = {
        "status": "requires_protocol_revision"
        if negative or overlaps
        else "chronology_passed",
        "negative_travel_count_cell_sum": negative,
        "overlapping_trips_cell_sum": overlaps,
        "note": "Sumy po komórkach/replikacjach, nie unikalne zdarzenia; nie korygowano historycznego modelu.",
    }
    (reports / "chronology-gate.json").write_text(json.dumps(gate, indent=2) + "\n")
    page = reports / "index.html"
    page.write_text(
        f'<!doctype html><meta charset="utf-8"><title>M5 #33</title><style>body{{font:15px system-ui;margin:30px}}img{{max-width:100%}}table{{font-size:12px}}</style><h1>M5 #33 - {"SMOKE" if raw.get("smoke") else "pełna siatka"}</h1><p>Gamma=0, historyczny model. Wyniki warunkowe; nie stwierdzamy istnienia ostrego progu. Kontrola bez szoku przy tym samym zapasie.</p><p>Chronologia: {escape(gate["status"])}. Ujemne odcinki (suma komórek): {negative}; nakładanie kursów: {overlaps}. Przy naruszeniach pełny przebieg wymaga osobnej decyzji o protokole.</p><p>N={raw["replications"]} na dzień; 95% CI Monte Carlo. Dni ważone równo. Krzywe źródeł mają różną ekspozycję. Pochodzenie parametrów: inputs/model-origins.parquet.</p>'
        + "".join(f'<img src="{p}">' for p in images)
        + summary.to_html(index=False, na_rep="brak wyniku")
    )
    return page
