"""Mapa interwencji i profile wygasania S2 z lokalnych danych GTFS."""

from html import escape

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import verify_snapshot


def render_shock_figures(run, analysis, output, protocol, summary):
    """Rysuje mapę interwencji i profile powrotu oraz zwraca sekcję HTML S2.

    Args:
        run: Katalog przebiegu z planem i współrzędnymi przystanków GTFS.
        analysis: Katalog analizy z impact-profiles.parquet.
        output: Istniejący katalog docelowych wykresów.
        protocol: Protokół z zakłóceniami i progami liczebności oraz powrotu.
        summary: Tabela podsumowań z metrykami sieci oznaczonymi __network__.

    Returns:
        Fragment HTML odwołujący się do zapisanych shock-map.png i shock-recovery.png.
        Profile mają równe wagi dni i replikacji; brakujące okna pozostają brakujące.

    Raises:
        ValueError: Snapshot wejść jest niepoprawny lub brak współrzędnych zakłócenia.
    """
    verify_snapshot(run / "partitions/inputs")
    stops = pd.read_parquet(run / "partitions/inputs/stops.parquet").copy()
    stops["stop_id"] = stops.stop_id.astype(str)
    stops = stops.drop_duplicates("stop_id").set_index("stop_id")
    plan = pd.read_parquet(run / "partitions/inputs/plan.parquet")
    profile = pd.read_parquet(analysis / "impact-profiles.parquet")
    shocks = next(v.shocks for v in protocol.variants if v.shocks)
    fig, ax = plt.subplots(figsize=(8, 7), constrained_layout=True)
    edges = plan[["stop_id", "to_stop"]].dropna().drop_duplicates()
    for row in edges.itertuples(index=False):
        if str(row.stop_id) not in stops.index or str(row.to_stop) not in stops.index:
            continue
        pair = stops.loc[[str(row.stop_id), str(row.to_stop)]]
        ax.plot(
            pair.stop_lon.astype(float),
            pair.stop_lat.astype(float),
            color="gray",
            alpha=0.15,
            lw=0.5,
        )
    for shock in shocks:
        if shock.from_stop not in stops.index or shock.to_stop not in stops.index:
            raise ValueError("brak współrzędnych źródła zakłócenia")
        a, b = stops.loc[shock.from_stop], stops.loc[shock.to_stop]
        x, y = (
            [float(a.stop_lon), float(b.stop_lon)],
            [float(a.stop_lat), float(b.stop_lat)],
        )
        ax.plot(x, y, "o-", color="crimson", lw=3)
        ax.annotate(
            "",
            xy=(x[1], y[1]),
            xytext=(x[0], y[0]),
            arrowprops={"arrowstyle": "->", "color": "crimson", "lw": 2},
        )
        ax.annotate(
            str(a.stop_name),
            (x[0], y[0]),
            xytext=(5, 8),
            textcoords="offset points",
            fontsize=8,
        )
        ax.annotate(
            str(b.stop_name),
            (x[1], y[1]),
            xytext=(5, -12),
            textcoords="offset points",
            fontsize=8,
        )
    ax.set_aspect(1 / np.cos(np.deg2rad(stops.stop_lat.astype(float).mean())))
    ax.set(
        xlabel="Długość geograficzna",
        ylabel="Szerokość geograficzna",
        title="Odcinek interwencji i sieć symulowanego zakresu",
    )
    fig.savefig(output / "shock-map.png", dpi=160)
    plt.close(fig)
    fig, ax = plt.subplots(figsize=(11, 4), constrained_layout=True)
    for variant, rows in profile.loc[profile.route_id.eq("__network__")].groupby(
        "variant", sort=True
    ):
        # Doby i powtórzenia mają równe wagi. Brakujące okna zachowujemy jako braki danych.
        complete = rows.assign(valid=rows.n.ge(protocol.metrics.min_n)).copy()
        complete.loc[~complete.valid, "mean_extra_s"] = np.nan
        curve = complete.groupby("bin_start_s").mean_extra_s.agg(
            lambda s: s.mean() if s.notna().all() else np.nan
        )
        ax.plot(curve.index / 3600, curve, label=variant)
    ax.axhline(
        protocol.impact.recovery_threshold_s,
        color="gray",
        ls="--",
        label="próg powrotu",
    )
    ax.set(
        xlabel="Godzina usługi GTFS",
        ylabel="Średni przyrost opóźnienia [s]",
        title="Kursy eksponowane i ich następcy w symulowanych blokach",
    )
    ax.legend()
    fig.savefig(output / "shock-recovery.png", dpi=160)
    plt.close(fig)
    network = summary.loc[summary.route_id.eq("__network__")]
    threshold = protocol.impact.threshold_s
    return f"""<h2>S2 — zasięg i wygasanie</h2>
<p>Kurs dotknięty: maksymalny przyrost opóźnienia przyjazdu ≥{threshold:g} s od początku zakłócenia do końca horyzontu. Mianownik odsetka: kursy z co najmniej jednym zdarzeniem w tym przedziale. Bezpośredni = przejazd odcinka w oknie; pośredni = jego następca w bloku, bez własnej ekspozycji.</p>
<p>Powrót: początek {protocol.impact.recovery_bins} kolejnych obserwowanych okien po {protocol.impact.bin_s // 60} min ze średnim przyrostem ≤{protocol.impact.recovery_threshold_s:g} s w kursach eksponowanych i ich następcach, po ostatnim obserwowanym przekroczeniu progu. Okno wymaga {protocol.metrics.min_n} zdarzeń. Brak potwierdzenia daje cenzurę prawostronną; recovery_restricted_s jest czasem ograniczonym końcem horyzontu, nie deklaracją powrotu.</p>
<p>CI dotyczy średniego efektu Monte Carlo. Brakujące czasy powrotu nie są usuwane w celu zwężenia CI. Macierz block_spread_courses obejmuje osiągalność w blokach; komórki różnych źródeł mogą się nakładać. Połączenia przez linie spoza zakresu są ucięte przez empiryczny warunek brzegowy.</p>
<img src="shock-map.png" alt="Mapa lokalnej interwencji"><img src="shock-recovery.png" alt="Profil wygasania">
{network.to_html(index=False, na_rep="brak wyniku", float_format=lambda x: f"{x:.4g}")}
<p>Analiza: {escape(analysis.name)}.</p>"""
