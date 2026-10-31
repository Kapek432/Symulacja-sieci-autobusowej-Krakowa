"""Raport regionalny scenariuszy warunkowych z jawnym kosztem czasowym."""

from html import escape
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.scenarios.protocol import ScenarioProtocol


def render_operational_figures(
    run: Path, analysis: Path, output: Path, protocol: ScenarioProtocol
) -> dict[str, Path]:
    """Rysuje wrażliwość i koszt, bez łączenia różnych kontekstów modelu.

    Args:
        run: Ukończony katalog realizacji, używany do opisu pochodzenia.
        analysis: Zweryfikowana analiza z summary.parquet i metrics.parquet.
        output: Katalog wyjściowy HTML, PNG i CSV.
        protocol: Protokół jednego jawnego kontekstu i jednej rodziny interwencji.

    Returns:
        Ścieżki raportu, tabeli i wykresów; NaN pozostają lukami, a przedziały
        opisują wyłącznie zmienność Monte Carlo przy stałych modelach i dniach.
    """
    output.mkdir(parents=True, exist_ok=True)
    summary = pd.read_parquet(analysis / "summary.parquet")
    holding = any(v.holding for v in protocol.variants)
    levels = {
        v.name: (v.holding.max_hold_s if v.holding else 0.0)
        if holding
        else (v.priority.eta_factor if v.priority else 1.0)
        for v in protocol.variants
    }
    variants = [v.name for v in protocol.variants if v.name not in {"hold0", "eta1"}]
    variants = sorted(variants, key=lambda v: levels[v])
    x = np.array([levels[v] for v in variants])
    scopes = sorted(s for s in summary.scope_id.unique() if s.startswith("downstream:"))
    directions = sorted({s.split(":")[1] for s in scopes}) or ["0"]
    fig, axes = plt.subplots(
        len(directions),
        2,
        figsize=(12, 4 * len(directions)),
        constrained_layout=True,
        squeeze=False,
    )
    for row, direction in enumerate(directions):
        for ax, metric in zip(axes[row], ["waiting_s", "sigma_e_s"]):
            for scope in [s for s in scopes if s.split(":")[1] == direction]:
                part = (
                    summary.loc[summary.metric.eq(metric) & summary.scope_id.eq(scope)]
                    .set_index("variant")
                    .reindex(variants)
                )
                ax.plot(
                    x,
                    part.effect,
                    marker="o",
                    label=f"przystanek +{scope.split(':')[-1]}",
                )
                ax.fill_between(x, part.ci_low, part.ci_high, alpha=0.15)
            ax.axhline(0, color="gray", lw=0.8)
            ax.set(
                title=f"Kierunek {direction}: {metric}",
                xlabel="Limit postoju [s]" if holding else "Mnożnik skali eta",
                ylabel="Wariant - baseline [s]",
            )
            ax.set_xticks(x)
            if scopes:
                ax.legend()
    fig.suptitle(f"{protocol.name}: {protocol.frozen_model.label}, 95% CI Monte Carlo")
    fig.savefig(output / "operational-sensitivity.png", dpi=150)
    plt.close(fig)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4), constrained_layout=True)
    overall = summary.loc[summary.scope_id.str.startswith("route:")]
    for ax, metric in zip(
        axes,
        [
            "hold_total_s" if holding else "minimum_travel_fraction",
            "trip_duration_median_s",
        ],
    ):
        part = (
            overall.loc[overall.metric.eq(metric)]
            .set_index("variant")
            .reindex(variants)
        )
        ax.plot(x, part.effect, marker="o")
        ax.fill_between(x, part.ci_low, part.ci_high, alpha=0.2)
        ax.axhline(0, color="gray", lw=0.8)
        ax.set(
            title=metric,
            xlabel="Limit postoju [s]" if holding else "Mnożnik skali eta",
            ylabel="Wariant - baseline",
        )
        ax.set_xticks(x)
    fig.savefig(output / "operational-cost.png", dpi=150)
    plt.close(fig)
    summary.to_csv(output / "operational-summary.csv", index=False)
    smoke = (
        "<p>SMOKE: próba techniczna, bez pełnego wnioskowania.</p>"
        if protocol.smoke
        else ""
    )
    note = (
        "Holding wyrównuje odstęp według informacji dostępnej przy gotowości; koszt obejmuje dodatkowy postój i czas pojazdu."
        if holding
        else "Priorytet zakłada mniejszą skalę eta na dwóch odcinkach; nie zmienia dryfu, u ani efektu dnia. Skala nie jest wariancją."
    )
    html = f"""<!doctype html><html lang="pl"><meta charset="utf-8"><title>{escape(protocol.name)}</title>
<style>body{{font:15px system-ui;margin:30px;max-width:1500px}}img{{max-width:100%}}table{{border-collapse:collapse;font-size:12px}}td,th{{border:1px solid #ccc;padding:4px}}</style>
<h1>{escape(protocol.name)}</h1><p>Kontekst: {escape(protocol.frozen_model.label)}. Scenariusze warunkowe, bez empirycznej estymacji skuteczności interwencji.</p>{smoke}
<p>{note}</p><p>{protocol.replications} replikacji na dzień; dni: {escape(", ".join(protocol.days))}. Modele reference i candidate mają osobne przebiegi i nie są łączone w jeden CI. Kandydat nie jest potwierdzonym lepszym modelem.</p>
<p>Efekt = wariant minus własny baseline. CI {protocol.confidence:.0%} z {protocol.bootstrap_resamples} bootstrapów całych replikacji po równym uśrednieniu dni. Brak dnia/wsparcia daje NaN i lukę; nie przeważamy dostępnych dni.</p>
<p>W opiera się na rzeczywistych przyjazdach i kompletnych odstępach [05:00,23:00). Główne regiony są za punktem kontroli; sam postój nie przesuwa wstecz jego przyjazdu. Koszt czasowy nie jest ważony popytem. Brak modelu pasażerów, pojemności i kongestii.</p>
<img src="operational-sensitivity.png" alt="Regionalne efekty z CI"><img src="operational-cost.png" alt="Koszt i czas kursu">
<h2>Wyniki, wsparcie i koszty</h2>{summary.to_html(index=False, na_rep="brak wyniku", float_format=lambda x: f"{x:.5g}")}
<p>Źródło: {escape(str(run))}; analiza: {escape(analysis.name)}.</p></html>"""
    page = output / "index.html"
    page.write_text(html, encoding="utf-8")
    return {
        "report": page,
        "sensitivity": output / "operational-sensitivity.png",
        "cost": output / "operational-cost.png",
        "summary": output / "operational-summary.csv",
    }
