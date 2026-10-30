"""Ponowne liczenie metryk i wykresów ze zweryfikowanych partycji zdarzeń."""

import hashlib
import json
from html import escape
from importlib.metadata import version
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.scenarios.metrics import score_replication
from krakbus.scenarios.runner import protocol_record, read_plan, read_variant_plan
from krakbus.scenarios.shock_metrics import score_impact_pair
from krakbus.scenarios.uncertainty import summarize_effects
from krakbus.validation.artifacts import completed_partition


def _identity(run, protocol):
    """Sprawdza zgodność protokołu analizy z tożsamością przebiegu.

    Args:
        run: Katalog z run.json.
        protocol: Protokół używany do raportowania.

    Returns:
        Słownik identity manifestu przebiegu.

    Raises:
        ValueError: Protokół raportowania różni się od protokołu symulacji.
    """
    identity = json.loads((run / "run.json").read_text())["identity"]
    if identity["protocol"] != protocol_record(protocol):
        raise ValueError("niezgodny protokół raportowania i symulacji")
    return identity


def write_metrics(run: Path, protocol) -> Path:
    """Wylicza metryki i zapisuje identyfikowalny snapshot analizy.

    Args:
        run: Katalog ukończonego eksperymentu z partycjami zdarzeń i wejść.
        protocol: Protokół zgodny z manifestem przebiegu.

    Returns:
        Katalog snapshotu metrics-*; zapisuje też summary.csv i wskaźnik analysis.json.

    Raises:
        ValueError: Niezgodny protokół, niepełne warianty/partycje, niespójna
            tożsamość pary lub niepoprawne dane do metryk i bootstrapu.
    """
    identity = _identity(run, protocol)
    plan = read_plan(run)
    operational = protocol.engine == "operational"
    if operational:
        from krakbus.scenarios.operational_metrics import (
            score_chronology,
            score_operational,
        )

        regions = pd.read_parquet(run / "partitions/inputs/regions.parquet")
    frames, reserves, profiles = [], [], []
    products = {}
    for key in identity["tasks"]:
        if not completed_partition(run, key):
            raise ValueError(f"niekompletna para {key}")
        root = run / "partitions" / key
        products[key] = sha256(root / "snapshot.json")
        events = pd.read_parquet(root / "events.parquet")
        if set(events.variant) != {v.name for v in protocol.variants}:
            raise ValueError("niekompletne warianty pary")
        day = events.service_date.unique()
        replication = events.replication.unique()
        if (
            len(day) != 1
            or len(replication) != 1
            or key != f"pair-{day[0]}-{replication[0]:04d}"
        ):
            raise ValueError("niespójna tożsamość pary")
        daily_plan = plan.loc[plan.service_date.eq(day[0])]
        for variant, ev in events.groupby("variant", sort=True):
            own_plan = (
                read_variant_plan(run, day[0], variant)
                if "frequency_tables" in identity
                else daily_plan
            )
            if operational:
                decisions = pd.read_parquet(root / "holding.parquet")
                decisions = decisions.loc[decisions.variant.eq(variant)]
                diag = pd.read_parquet(root / "chronology.parquet")
                diag = diag.loc[diag.variant.eq(variant)]
                frames.append(
                    score_operational(
                        ev, own_plan, regions, decisions, protocol.metrics
                    )
                )
                frames.append(score_chronology(diag, own_plan, protocol.metrics))
            else:
                frames.append(score_replication(ev, own_plan, protocol.metrics))
        impact, profile = score_impact_pair(events, daily_plan, protocol)
        if not impact.empty:
            frames.append(impact)
            profiles.append(profile)
        if replication[0] == 0:
            reserves.append(pd.read_parquet(root / "reserve.parquet"))
    metrics = pd.concat(frames, ignore_index=True)
    summary = summarize_effects(metrics, protocol)
    metadata = {
        "protocol": protocol_record(protocol),
        "partitions": products,
        "inputs_sha": sha256(run / "partitions/inputs/snapshot.json"),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ("numpy", "pandas", "scipy", "pyarrow", "matplotlib")
        },
    }
    digest = hashlib.sha256(json.dumps(metadata, sort_keys=True).encode()).hexdigest()[
        :16
    ]
    analysis = create_snapshot(
        run / "analyses",
        f"metrics-{digest}",
        metadata,
        {
            "metrics.parquet": metrics,
            "summary.parquet": summary,
            "reserve.parquet": pd.concat(reserves, ignore_index=True),
            **(
                {"impact-profiles.parquet": pd.concat(profiles, ignore_index=True)}
                if profiles
                else {}
            ),
        },
        {},
    )
    summary.to_csv(analysis / "summary.csv", index=False)
    atomic_write_bytes(
        run / "analysis.json",
        json.dumps({"path": str(analysis.relative_to(run))}).encode(),
    )
    return analysis


def render_report(run: Path, protocol) -> Path:
    """Generuje HTML i wykresy na podstawie zweryfikowanego snapshotu metryk.

    Args:
        run: Katalog przebiegu z analysis.json.
        protocol: Protokół zgodny z symulacją i analizą metryk.

    Returns:
        Ścieżka reports/<nazwa analizy>/index.html z wykresami w tym samym katalogu.

    Raises:
        ValueError: Analiza wychodzi poza katalog przebiegu, protokoły są niezgodne
            lub wejścia i zdarzenia zmieniły się od zapisanej analizy.
    """
    _identity(run, protocol)
    relative = json.loads((run / "analysis.json").read_text())["path"]
    analysis = run / relative
    if not analysis.resolve().is_relative_to(run.resolve()):
        raise ValueError("raport poza katalogiem")
    record = verify_snapshot(analysis)
    if record["metadata"]["protocol"] != protocol_record(protocol):
        raise ValueError("niezgodny protokół metryk")
    if (
        sha256(run / "partitions/inputs/snapshot.json")
        != record["metadata"]["inputs_sha"]
    ):
        raise ValueError("zmienione wejścia względem analizy")
    verify_snapshot(run / "partitions/inputs")
    for key, expected in record["metadata"]["partitions"].items():
        if (
            not completed_partition(run, key)
            or sha256(run / "partitions" / key / "snapshot.json") != expected
        ):
            raise ValueError("zmienione zdarzenia względem raportu")
    summary = pd.read_parquet(analysis / "summary.parquet")
    metrics = pd.read_parquet(analysis / "metrics.parquet")
    reserves = pd.read_parquet(analysis / "reserve.parquet")
    output = run / "reports" / analysis.name
    output.mkdir(parents=True, exist_ok=True)
    if protocol.engine == "operational":
        from krakbus.scenarios.operational_report import render_operational_figures

        return render_operational_figures(run, analysis, output, protocol)["report"]
    reference = (
        "reblock_control"
        if "reblock_control" in protocol.references
        else protocol.references[0]
    )
    plot_summary = (
        summary.loc[summary.reference.eq(reference)]
        if "reference" in summary
        else summary
    )
    fig, axes = plt.subplots(1, 3, figsize=(14, 4), constrained_layout=True)
    for ax, metric in zip(axes, ["delay_median_s", "loop_absorption_s", "waiting_s"]):
        part = plot_summary.loc[
            plot_summary.metric.eq(metric)
            & plot_summary.variant.ne(reference)
            & plot_summary.status.eq("ok")
        ]
        for variant, rows in part.groupby("variant", sort=True):
            x = np.arange(len(rows))
            ax.errorbar(
                x,
                rows.effect,
                yerr=[rows.effect - rows.ci_low, rows.ci_high - rows.effect],
                marker="o",
                capsize=3,
                label=variant,
            )
            ax.set_xticks(x, rows.route_id)
        ax.axhline(0, color="gray", lw=0.8)
        ax.set(title=metric, ylabel=f"scenariusz − {reference} [s]")
        if not part.empty:
            ax.legend(fontsize=8)
    fig.savefig(output / "effects.png", dpi=150)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(10, 5), constrained_layout=True)
    part = mean_position_curves(metrics)
    for (route, variant), group in part.groupby(["route_id", "variant"], sort=True):
        curve = group.set_index("position_bin").value
        ax.plot(
            (curve.index + 0.5) / protocol.metrics.position_bins,
            curve,
            label=f"{route} {variant}",
        )
    ax.set(
        xlabel="Pozycja na trasie",
        ylabel="sigma_e [s]",
        title="Średnie po dniach i replikacjach",
    )
    if not part.empty:
        ax.legend(fontsize=7, ncols=3)
    fig.savefig(output / "sigma-position.png", dpi=150)
    plt.close(fig)
    cost = (
        reserves.groupby(["service_date", "variant"])
        .agg(
            n_transitions=("eligible", "sum"),
            n_changed=("changed", "sum"),
            total_change_s=("change_s", "sum"),
            median_change_s=("change_s", "median"),
        )
        .reset_index()
    )
    heading = (
        "SMOKE — wynik techniczny, nie pełny eksperyment"
        if protocol.smoke
        else "Pełny eksperyment"
    )
    s2_html = ""
    if any(v.shocks for v in protocol.variants):
        from krakbus.scenarios.shock_report import render_shock_figures

        s2_html = render_shock_figures(run, analysis, output, protocol, summary)
    scenario_note = (
        "S2: lokalny skok u; u.spatial=independent oznacza brak automatycznej fali między sąsiednimi odcinkami. Dalsze skutki przechodzą przez symulowane obiegi. Zakłócenie jest wybierane według rozkładowego czasu odjazdu, zgodnie z modelem M3."
        if s2_html
        else "S1 zmienia efektywny zapas w regule pętli bez przebudowy rozkładu. Nie jest to gotowy plan obiegów ani oszacowanie kosztu floty."
    )
    s3_html = ""
    if any(v.frequency for v in protocol.variants):
        from krakbus.scenarios.frequency_report import render_frequency_figures

        paths = render_frequency_figures(run, protocol, analysis)
        resources = pd.read_csv(paths["resources"])
        s3_html = "<h2>S3: zasoby rozkładowe</h2>" + resources.to_html(index=False)
        s3_html += '<img src="frequency-headways.png" alt="Odstępy"><img src="frequency-blocks.png" alt="Obiegi">'
        scenario_note = "S3: główny efekt częstotliwości względem reblock_control; osobne referencje w tabeli. Obiegi zachłanne z obrotem 360 s i zgodnymi terminalami. Liczba bloków nie dowodzi minimalnej floty. Bez kosztów finansowych, kierowców i zajezdni; gamma=0, bez sprzężenia popytu, pojemności i obsługi."
    effect_note = (
        f"Referencja efektu wskazana w kolumnie reference; główne wykresy względem {escape(reference)}."
        if "reference" in summary
        else "Efekt = scenariusz minus baseline."
    )
    reserve_html = (
        "<h2>Zmiana zapasu (sekundy na przejście i suma; nie koszt finansowy)</h2>"
        + cost.to_html(index=False)
    )
    if s3_html:
        transitions = cost[["service_date", "variant", "n_transitions"]]
        reserve_html = (
            "<h2>Rzeczywiste przejścia w planie wariantu</h2>"
            + transitions.to_html(index=False)
        )
        reserve_html += "<p>Zmiana poprzednika wynika z przebudowy obiegu; nie interpretujemy różnicy przerw jako interwencji mnożnikiem S1. Pełny audyt poprzedników znajduje się w tabelach audit.</p>"
    text = f"""<!doctype html><html lang="pl"><meta charset="utf-8"><title>M5 {escape(protocol.name)}</title>
<style>body{{font:15px system-ui;max-width:1500px;margin:30px auto;padding:0 20px}}table{{border-collapse:collapse;font-size:12px}}td,th{{border:1px solid #ccc;padding:5px}}img{{max-width:100%}}</style>
<h1>M5 {escape(protocol.name)}</h1><h2>{heading}</h2>
<p>{protocol.replications} replikacji; dni: {escape(", ".join(protocol.days))}. {effect_note}</p>
<p>CI Monte Carlo ({protocol.confidence:.0%}) opisuje średni sparowany efekt warunkowo na zamrożonym modelu i tych dniach. Nie obejmuje niepewności kalibracji ani reprezentatywności dni.</p>
<p>{scenario_note}</p>
{s2_html}
{s3_html}
<p>W przybliża oczekiwanie losowo przychodzących pasażerów, bez ograniczeń pojemności i bez planowania przyjścia według rozkładu; uwzględnia tylko kompletne odstępy w ustalonym oknie. sigma_e to odchylenie błędu odstępu według kolejności rozkładowej. Korelacja wspólnych przyrostów nie dowodzi kierunku przyczynowego.</p>
<img src="effects.png" alt="Efekty z CI"><img src="sigma-position.png" alt="Rozrzut wzdłuż trasy">
<h2>Efekty i liczebności</h2>{summary.to_html(index=False, na_rep="brak wyniku", float_format=lambda x: f"{x:.4g}")}
{reserve_html}
<p>Rezerwy policzono raz na dzień, bez mnożenia przez replikacje. Źródło: {escape(str(analysis))}.</p></html>"""
    (output / "index.html").write_text(text, encoding="utf-8")
    return output / "index.html"


def mean_position_curves(metrics: pd.DataFrame) -> pd.DataFrame:
    """Uśrednia krzywe rozrzutu bez usuwania brakujących dni lub replikacji.

    Args:
        metrics: Długa tabela miar z route_id, variant, position_bin, metric i value.

    Returns:
        Średnie sigma_e_position_s w sekundach dla linii, wariantu i przedziału
        pozycji; obecność NaN w grupie daje NaN zamiast zmiany jej wag.
    """
    part = metrics.loc[metrics.metric.eq("sigma_e_position_s")]
    return (
        part.groupby(["route_id", "variant", "position_bin"], sort=True)
        .value.agg(lambda s: s.mean() if s.notna().all() else np.nan)
        .reset_index()
    )
