"""Publikuje odsetki przenoszenia opóźnień GPS i niepewność między dobami TEST."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition

matplotlib.use("Agg")
from matplotlib import pyplot as plt

RESERVES = ["0-<5", "5-<10", "10-<15", "15+"]
DELAYS = ["<5", "5-<10", "10+"]
MODES = ["planned_endpoints", "same_vehicle", "observed_sequence"]
SCOPES = ["all", "without_704"]
CELL = ["mode_name", "scope", "reserve_bin_min", "end_delay_bin_min"]


def percentage(value):
    """Formatuje odsetek, zachowując brak danych zamiast napisu nan%."""
    return f"{value:.1f}%".replace(".", ",") if np.isfinite(value) else "Brak par"


def chronology_sensitivity(links):
    """Audytuje ujemny rzeczywisty postój i liczy osobny wariant bez takich par."""
    same = links.vehicle_status.eq("same")
    gap = links.reserve_s + links.dep_delay_s - links.end_delay_s
    reversed_time = gap.lt(0)
    audit = {
        "n_negative_gap_same_vehicle": int((same & reversed_time).sum()),
        "n_negative_gap_observed_sequence": int(
            (links.observed_consecutive & reversed_time).sum()
        ),
        "n_chronological_vehicle": int((same & ~reversed_time).sum()),
        "min_actual_gap_s": float(gap.loc[same].min()) if same.any() else np.nan,
    }
    selected = links.loc[same & gap.ge(0)].copy()
    selected["reserve_bin_min"] = pd.cut(
        selected.reserve_s, [0, 300, 600, 900, np.inf], right=False, labels=RESERVES
    )
    selected["end_delay_bin_min"] = pd.cut(
        selected.end_delay_s, [-np.inf, 300, 600, np.inf], right=False, labels=DELAYS
    )
    selected["delayed"] = selected.dep_delay_s.ge(120)
    grid = pd.MultiIndex.from_product([RESERVES, DELAYS], names=CELL[-2:])
    frames = []
    for scope in SCOPES:
        current = (
            selected
            if scope == "all"
            else selected.loc[
                selected.route_id.ne("704") & selected.prev_route_id.ne("704")
            ]
        )
        counts = (
            current.groupby(CELL[-2:], observed=True)
            .delayed.agg(n_pairs="size", n_delayed="sum")
            .reindex(grid, fill_value=0)
            .reset_index()
        )
        frames.append(counts.assign(scope=scope, mode_name="chronological_vehicle"))
    return pd.concat(frames, ignore_index=True), audit


def cluster_rate(n, k):
    """Iloraz sum i bootstrap całych dni; pusty bootstrap nie jest wynikiem 0%."""
    n, k = np.asarray(n, dtype=int), np.asarray(k, dtype=int)
    if (
        not len(n)
        or len(n) != len(k)
        or (n < 0).any()
        or (k < 0).any()
        or (k > n).any()
    ):
        raise ValueError("niepoprawne liczniki dobowe")
    rng = np.random.default_rng(69007)
    draws = rng.integers(0, len(n), (5000, len(n)))
    denominator = n[draws].sum(axis=1)
    empty = int((denominator == 0).sum())
    point = 100 * k.sum() / n.sum() if n.sum() else np.nan
    lo, hi = np.nan, np.nan
    if empty == 0 and len(n) >= 2:
        lo, hi = np.quantile(100 * k[draws].sum(axis=1) / denominator, [0.025, 0.975])
    return {
        "n_pairs": int(n.sum()),
        "n_delayed": int(k.sum()),
        "percent": float(point),
        "ci95_low_pct": float(lo),
        "ci95_high_pct": float(hi),
        "n_days": len(n),
        "n_days_with_pairs": int((n > 0).sum()),
        "bootstrap_empty": empty,
        "mean_daily_percent": float(np.mean(100 * k[n > 0] / n[n > 0]))
        if (n > 0).any()
        else np.nan,
        "small_sample": bool(n.sum() < 30),
    }


def summarize(counts, groups):
    """Zachowuje puste komórki i równe losowania dni dla obu zakresów 704."""
    frames, differences = [], []
    for name, days in groups.items():
        current = counts.loc[counts.day.isin(days)]
        for cell, part in current.groupby(CELL, sort=True):
            part = part.set_index("day").reindex(days)
            if part.n_pairs.isna().any():
                raise ValueError("brak komórki dobowej")
            frames.append(
                {
                    "group": name,
                    **dict(zip(CELL, cell, strict=True)),
                    **cluster_rate(part.n_pairs, part.n_delayed),
                }
            )
        for cell, part in current.groupby(
            ["mode_name", "reserve_bin_min", "end_delay_bin_min"], sort=True
        ):
            n = part.pivot(index="day", columns="scope", values="n_pairs").reindex(days)
            k = part.pivot(index="day", columns="scope", values="n_delayed").reindex(
                days
            )
            rng = np.random.default_rng(69007)
            draws = rng.integers(0, len(days), (5000, len(days)))
            ratios = []
            empty = False
            for scope in SCOPES:
                denominator = n[scope].to_numpy(int)[draws].sum(axis=1)
                if (denominator == 0).any():
                    empty = True
                with np.errstate(divide="ignore", invalid="ignore"):
                    ratios.append(
                        100 * k[scope].to_numpy(int)[draws].sum(axis=1) / denominator
                    )
            lo, hi = (
                np.quantile(ratios[1] - ratios[0], [0.025, 0.975])
                if not empty and len(days) >= 2
                else [np.nan, np.nan]
            )
            points = [
                100 * k[s].sum() / n[s].sum() if n[s].sum() else np.nan for s in SCOPES
            ]
            differences.append(
                {
                    "group": name,
                    "mode_name": cell[0],
                    "reserve_bin_min": cell[1],
                    "end_delay_bin_min": cell[2],
                    "without704_minus_all_pp": points[1] - points[0],
                    "ci95_low_pp": lo,
                    "ci95_high_pp": hi,
                    "bootstrap_has_empty": empty,
                }
            )
    return pd.DataFrame(frames), pd.DataFrame(differences)


def publish(source):
    """Sprawdza komplet zadeklarowanych dób i publikuje wyłącznie agregaty bez identyfikatorów pojazdów."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    ref_path = source.parent / "comparison-test/run.json"
    ref = json.loads(ref_path.read_text())["identity"]
    if (
        sha256(ref_path) != contract["reference_run_sha256"]
        or ref["days"] != contract["days"]
    ):
        raise ValueError("niezgodny główny TEST")
    frames, audits, manifests = [], [], {}
    expected = pd.MultiIndex.from_product([MODES, SCOPES, RESERVES, DELAYS], names=CELL)
    for day, cohort in contract["days"].items():
        if not completed_partition(source, day):
            raise ValueError("brak doby " + day)
        path = source / "partitions" / day
        frame = pd.read_parquet(path / "counts.parquet")
        actual = pd.MultiIndex.from_frame(frame[CELL])
        if (
            actual.has_duplicates
            or set(actual) != set(expected)
            or not frame.day.eq(day).all()
            or not frame.cohort.eq(cohort).all()
        ):
            raise ValueError("niepełna siatka komórek")
        if (
            not frame.n_pairs.ge(0).all()
            or not frame.n_delayed.between(0, frame.n_pairs).all()
        ):
            raise ValueError("niepoprawne liczniki")
        audit = pd.read_parquet(path / "audit.parquet")
        if len(audit) != 1 or not audit.day.eq(day).all():
            raise ValueError("brak audytu doby")
        record = audit.iloc[0]
        totals = frame.loc[frame.scope.eq("all")].groupby("mode_name").n_pairs.sum()
        for mode, field in [
            ("planned_endpoints", "n_good_endpoints"),
            ("same_vehicle", "n_same_vehicle"),
            ("observed_sequence", "n_observed_sequence"),
        ]:
            if int(totals[mode]) != int(record[field]):
                raise ValueError("niezgodność audytu i komórek")
        if (
            record.n_same_vehicle
            + record.n_different_vehicle
            + record.n_missing_vehicle
            != record.n_good_endpoints
            or record.n_good_endpoints + record.n_missing_endpoints
            != record.n_nonnegative_links
        ):
            raise ValueError("niezgodność audytu jakości")
        links = pd.read_parquet(path / "links.parquet")
        extra, chronology = chronology_sensitivity(links)
        if len(links) != int(record.n_good_endpoints):
            raise ValueError("niezgodność liczby par źródłowych")
        frames.append(
            pd.concat([frame, extra.assign(day=day, cohort=cohort)], ignore_index=True)
        )
        audits.append(audit.assign(cohort=cohort, **chronology))
        manifests[day] = sha256(path / "snapshot.json")
    counts = pd.concat(frames, ignore_index=True)
    audit = pd.concat(audits, ignore_index=True)
    days = contract["days"]
    groups = {
        "ordinary": [d for d, c in days.items() if c == "test"],
        "weekday": [
            d for d, c in days.items() if c == "test" and pd.Timestamp(d).dayofweek < 5
        ],
        "weekend": [
            d for d, c in days.items() if c == "test" and pd.Timestamp(d).dayofweek >= 5
        ],
        "special": [d for d, c in days.items() if c == "special_test"],
    }
    summary, differences = summarize(counts, groups)
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    tables = {
        "daily": counts,
        "audit": audit,
        "summary": summary,
        "without704": differences,
    }
    for name, table in tables.items():
        table.to_csv(out / ("propagation-test-" + name + ".csv"), index=False)
    ordinary = summary.loc[summary.group.eq("ordinary")]
    main = ordinary.loc[ordinary.mode_name.eq("same_vehicle")]
    chart = ordinary.loc[ordinary.mode_name.eq("chronological_vehicle")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), layout="constrained", sharey=True)
    for ax, scope, title in zip(
        axes, SCOPES, ["Wszystkie linie", "Bez par z linią 704"], strict=True
    ):
        frame = chart.loc[chart.scope.eq(scope)]
        rates = frame.pivot(
            index="end_delay_bin_min", columns="reserve_bin_min", values="percent"
        ).reindex(index=DELAYS, columns=RESERVES)
        ns = frame.pivot(
            index="end_delay_bin_min", columns="reserve_bin_min", values="n_pairs"
        ).reindex_like(rates)
        scale = ax.imshow(
            rates.to_numpy(float), cmap="Blues", vmin=0, vmax=100, aspect="auto"
        )
        for i, j in np.ndindex(rates.shape):
            value, n = rates.iloc[i, j], ns.iloc[i, j]
            label = (
                f"{value:.1f}%\nn = {int(n):,}".replace(",", " ").replace(".", ",")
                + ("\nmała próba" if n < 30 else "")
                if np.isfinite(value)
                else "Brak par"
            )
            ax.text(
                j,
                i,
                label,
                ha="center",
                va="center",
                fontsize=9,
                color="white" if value > 55 else "#142032",
            )
        ax.set(
            title=title,
            xticks=range(4),
            xticklabels=RESERVES,
            yticks=range(3),
            yticklabels=DELAYS,
            xlabel="Planowana przerwa [min]",
        )
    axes[0].set_ylabel("Opóźnienie poprzedniego przyjazdu [min]")
    fig.suptitle(
        "Odjazd kolejnego kursu co najmniej 2 min po planie\n"
        "GPS, zwykłe doby TEST po kontroli kolejności zdarzeń"
    )
    fig.colorbar(scale, ax=axes, label="Odsetek odjazdów [%]", shrink=0.8)
    figure = ROOT / "docs/figures/final-v1/gps-propagation-test.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)
    lines = []
    for scope, label in zip(SCOPES, ["Wszystkie linie", "Bez 704"], strict=True):
        for reserve in RESERVES:
            row = main.loc[
                main.scope.eq(scope)
                & main.reserve_bin_min.eq(reserve)
                & main.end_delay_bin_min.eq("10+")
            ].iloc[0]
            interval = (
                f"[{row.ci95_low_pct:.1f}; {row.ci95_high_pct:.1f}]"
                if np.isfinite(row.ci95_low_pct)
                else "Brak przedziału"
            )
            lines.append(
                f"| {label} | {reserve} | {int(row.n_pairs)} | {percentage(row.percent)} | {interval} | {int(row.n_days_with_pairs)} |"
            )
    totals = (
        counts.loc[counts.day.isin(groups["ordinary"]) & counts.scope.eq("all")]
        .groupby("mode_name")
        .n_pairs.sum()
    )
    n_without = int(main.loc[main.scope.eq("without_704"), "n_pairs"].sum())
    no704small = main.loc[
        main.scope.eq("without_704")
        & main.reserve_bin_min.eq("0-<5")
        & main.end_delay_bin_min.eq("<5")
    ].iloc[0]
    allsmall = main.loc[
        main.scope.eq("all")
        & main.reserve_bin_min.eq("0-<5")
        & main.end_delay_bin_min.eq("<5")
    ].iloc[0]
    ordinary_audit = audit.loc[audit.day.isin(groups["ordinary"])]
    planned_total = int(ordinary_audit.n_nonnegative_links.sum())
    coverage_pct = (
        100 * int(totals["planned_endpoints"]) / planned_total
        if planned_total
        else np.nan
    )
    delayed_rows = main.loc[
        main.scope.eq("all") & main.end_delay_bin_min.eq("10+")
    ].set_index("reserve_bin_min")
    primary = summary.loc[
        summary.group.eq("ordinary")
        & summary.scope.eq("all")
        & summary.mode_name.eq("same_vehicle")
    ].set_index(["reserve_bin_min", "end_delay_bin_min"])
    consecutive = summary.loc[
        summary.group.eq("ordinary")
        & summary.scope.eq("all")
        & summary.mode_name.eq("observed_sequence")
    ].set_index(["reserve_bin_min", "end_delay_bin_min"])
    common = primary[["n_pairs", "percent"]].join(
        consecutive[["n_pairs", "percent"]], lsuffix="_primary", rsuffix="_consecutive"
    )
    common = common.loc[
        common.n_pairs_primary.ge(30) & common.n_pairs_consecutive.ge(30)
    ]
    max_sequence_delta = (
        float((common.percent_primary - common.percent_consecutive).abs().max())
        if len(common)
        else np.nan
    )
    chronological = summary.loc[
        summary.group.eq("ordinary")
        & summary.scope.eq("all")
        & summary.mode_name.eq("chronological_vehicle")
    ].set_index(["reserve_bin_min", "end_delay_bin_min"])
    chronology_lines = []
    for reserve in RESERVES:
        key = (reserve, "10+")
        before, after = primary.loc[key], chronological.loc[key]
        chronology_lines.append(
            f"| {reserve} | {int(before.n_pairs)} | {percentage(before.percent)} | {int(after.n_pairs)} | {percentage(after.percent)} |"
        )
    reversed_ordinary = int(ordinary_audit.n_negative_gap_same_vehicle.sum())
    reversed_all = int(audit.n_negative_gap_same_vehicle.sum())
    sequence_reversed = int(audit.n_negative_gap_observed_sequence.sum())
    n_chronological = int(ordinary_audit.n_chronological_vehicle.sum())
    min_gap = float(audit.min_actual_gap_s.min())
    ordinary_days = sorted(d for d, c in contract["days"].items() if c == "test")
    ordinary_text = ", ".join(ordinary_days)
    report = f"""# Przenoszenie opóźnienia na następny kurs - końcowy TEST GPS

Sprawdziliśmy, jak często autobus rusza w kolejny kurs co najmniej dwie minuty po planie, zależnie od spóźnienia poprzedniego przyjazdu i długości planowanej przerwy. Analiza obejmuje {len(ordinary_days)} zwykłych dób TEST ({ordinary_text}). Doby 10-12 listopada oceniamy osobno. To obserwacje GPS, bez symulacji i bez ponownego dopasowania modelu.

## Co oznacza para kursów

Poprzednika wyznacza obieg GTFS. Potrzebujemy dobrego przyjazdu na rzeczywisty ostatni przystanek poprzednika i dobrego odjazdu z pierwszego przystanku następcy. Nie zastępujemy brakującego końca ostatnim widocznym przystankiem ani nie przeskakujemy niewidocznego kursu. Główna próba wymaga tego samego niepustego identyfikatora pojazdu na obu końcach pary, zgodnie z [wcześniejszą analizą CALIB](obserwacje-gps.md#przenoszenie-opóźnienia-na-kolejny-kurs). Kursy z niejednoznacznym pojazdem odrzuca już normalizacja zdarzeń.

W zwykłych dobach TEST znaleźliśmy {int(totals["planned_endpoints"])} par z oboma dobrymi końcami; {int(totals["same_vehicle"])} potwierdziło ten sam pojazd. W dodatkowej kontroli {int(totals["observed_sequence"])} par było również kolejnymi kursami tego pojazdu w dostępnych raportach GPS, ze zgodnością z następnikiem GTFS. Brak raportów może jednak ukryć pośredni kurs. Plan zawiera {planned_total} połączeń z nieujemną przerwą; oba dobre końce obserwowaliśmy w {coverage_pct:.1f}% z nich. Dokładny audyt braków i podmian pojazdu znajduje się w tabeli źródłowej.

## Odsetki według przerwy i spóźnienia

Wykres pokazuje pary dla tego samego pojazdu, w których odjazd następnego kursu nie wypada przed przyjazdem poprzedniego. Pierwsza tabela zachowuje definicję porównywalną z CALIB i obejmuje także {reversed_ordinary} par z niespójną chronologią. Obie próby zestawiamy w sekcji o kontroli chronologii.

![Odsetki i liczebności par GPS w zwykłych dobach TEST](../figures/final-v1/gps-propagation-test.png)

Każda komórka pokazuje odsetek odjazdów opóźnionych o co najmniej 120 s oraz liczbę par n. Przykładowo 40% oznacza cztery takie odjazdy na dziesięć par o wskazanej przerwie i spóźnieniu przyjazdu. Wynik jest ilorazem sum liczników wszystkich par w zwykłych dobach TEST, jak w analizie CALIB. Nie jest średnią dobowych odsetków; tę zapisaliśmy oddzielnie. Brak par nie oznacza odsetka 0%. Komórki z n<30 są oznaczone jako mała próba.

Przedziały są lewostronnie domknięte: 5-<10 min oznacza od 5 do mniej niż 10 minut. Przyjazdy poniżej 5 min obejmują także przyjazdy przed czasem. Planowana przerwa oznacza różnicę między planowym przyjazdem poprzednika i odjazdem następcy; nie jest dodatkowym czasem odpoczynku ponad wymagane minimum obrotu.

Poniższa tabela rozwija wiersz przyjazdów spóźnionych co najmniej 10 minut. Przedziały 95% pochodzą z 5000 losowań całych dób z powtórzeniami (seed 69007), z ponownym liczeniem ilorazu sum par. Jeśli choć jedno losowanie ma pusty mianownik, przedział pozostaje niedostępny; liczba takich losowań jest jawna w CSV. Kolumna dni mówi, ile dób zawierało pary danej komórki.

| Zakres | Planowana przerwa [min] | Pary n | Odjazd >=2 min po planie | 95% przedział [%] | Dni z parami |
| --- | --- | ---: | ---: | --- | ---: |
{chr(10).join(lines)}

Wśród przyjazdów spóźnionych co najmniej 10 minut kolejny odjazd był spóźniony o co najmniej dwie minuty w {percentage(delayed_rows.loc["5-<10", "percent"])} par z przerwą 5-<10 min, {percentage(delayed_rows.loc["10-<15", "percent"])} z przerwą 10-<15 min i {percentage(delayed_rows.loc["15+", "percent"])} z przerwą co najmniej 15 min. W badanych rozkładach dłuższe przerwy wiążą się z rzadszym przenoszeniem dużych spóźnień. Dla przerwy krótszej niż 5 min otrzymaliśmy {percentage(delayed_rows.loc["0-<5", "percent"])} na {int(delayed_rows.loc["0-<5", "n_pairs"])} parach.

## Dlaczego osobno bez linii 704

W analizie CALIB linia 704 była silnie reprezentowana wśród bardzo krótkich przerw, dlatego utrzymaliśmy wcześniej zaplanowaną kontrolę. Usuwamy parę, jeśli którykolwiek kurs należy do 704; główny wynik nadal obejmuje wszystkie linie. Po tej zmianie w zwykłym TEST pozostaje {n_without} par.

Dla przerw krótszych niż 5 min i poprzedniego przyjazdu opóźnionego o mniej niż 5 min odsetek wynosi {percentage(allsmall.percent)} przy {int(allsmall.n_pairs)} parach, a bez 704 {percentage(no704small.percent)} przy {int(no704small.n_pairs)} parach. Tabela różnic zachowuje wspólne losowania dni dla obu zakresów; jednostką różnicy są punkty procentowe.

## Kontrola chronologii końców

Sam identyfikator pojazdu nie gwarantuje, że czasy końców są spójne. Rzeczywisty odstęp między przyjazdem i następnym odjazdem liczymy jako planowana przerwa + opóźnienie odjazdu - opóźnienie poprzedniego przyjazdu. Wynik ujemny oznacza, że odjazd wypada przed przyjazdem. W zwykłym TEST dotyczy to {reversed_ordinary} z {int(totals["same_vehicle"])} par, a w całym TEST {reversed_all}. Największe odwrócenie wynosi {-min_gap:.0f} s. Nawet {sequence_reversed} z tych par w całym TEST przechodzi kontrolę kolejności kursów w raportach, więc sama ta kontrola nie rozwiązuje problemu.

Zachowaliśmy pierwotną definicję dla porównania z CALIB i policzyliśmy osobno wariant `chronological_vehicle`, który wymaga tego samego pojazdu oraz nieujemnego rzeczywistego odstępu. To dodatkowa kontrola jakości po wykryciu problemu; nie zmienia zamrożonych zdarzeń, kalibracji ani wcześniejszych ocen modeli. W zwykłych dobach pozostaje {n_chronological} par. Tabela dotyczy poprzedniego przyjazdu spóźnionego co najmniej 10 minut.

| Planowana przerwa [min] | Pary przed kontrolą | Odsetek przed kontrolą | Pary z poprawną chronologią | Odsetek po kontroli |
| --- | ---: | ---: | ---: | ---: |
{chr(10).join(chronology_lines)}

Wniosek o rzadszych późnych odjazdach przy dłuższych przerwach pozostaje podobny. Odsetki po kontroli chronologii są osobnym wynikiem na lepiej sprawdzonym podzbiorze; pierwszej tabeli nie traktujemy jako zbioru wszystkich fizycznie spójnych par. Dane nie pozwalają ustalić przyczyny każdego odwrócenia czasu. Audyt źródłowych znaczników i rekonstrukcji końców pozostaje ograniczeniem jakości GPS. Przedziały dla wariantu z poprawną chronologią są w tabeli zbiorczej CSV.

## Kontrola następstwa i ograniczenia

W tabeli wyników tryb `planned_endpoints` obejmuje same dobre końce planowej pary, `same_vehicle` dodatkowo potwierdza pojazd, a `observed_sequence` także następstwo w dostępnych raportach. Kontrola następstwa nie zastępuje po cichu definicji użytej w CALIB. Osobne grupy `weekday`, `weekend` i `special` odpowiadają dniom roboczym, weekendowym i nietypowym.

Po potwierdzeniu następstwa w raportach zostaje {int(totals["observed_sequence"])} z {int(totals["same_vehicle"])} par. W komórkach obu definicji mających co najmniej 30 par największa zmiana odsetka wynosi {max_sequence_delta:.2f} punktu procentowego. Kontrola zachowuje podobny wzorzec odsetków w tych dobach; nie jest to test równoważności statystycznej. Kontrola kolejności kursów i kontrola chronologii końców sprawdzają różne własności danych.

To zależność obserwacyjna. Dłuższe przerwy mogą występować na innych liniach, terminalach i o innych godzinach, więc różnica odsetków nie jest skutkiem przyczynowym wydłużenia przerwy. Jakość i kompletność GPS ograniczają dobór par. Pary jednego pojazdu i tej samej doby są zależne; bootstrap losuje doby, nie pojedyncze pary. Stabilność sezonowa wymagałaby dłuższej obserwacji. Analiza ocenia zachowanie rzeczywistych odjazdów i nie przesądza jeszcze, czy DES odtwarza tę warunkową zależność.

## Odtwarzalność

Zestaw dobowych partycji wskazuje dokładnie te same zamrożone obserwacje i rozkłady co główny TEST. Nie zmieniono produkcyjnego kodu przetwarzania ani poprzednich wyników. Szczegółowe pary i identyfikatory pojazdów pozostają lokalnie w `{source.relative_to(ROOT)}`; publikujemy wyłącznie agregaty.

Polecenia: `uv run python tools/calibration/run_final_propagation.py`, następnie `uv run python tools/reports/publish_final_propagation.py`. [Komórki dobowe](../benchmarks/final-v1/propagation-test-daily.csv), [grupy i przedziały](../benchmarks/final-v1/propagation-test-summary.csv), [różnice bez 704](../benchmarks/final-v1/propagation-test-without704.csv), [audyt jakości](../benchmarks/final-v1/propagation-test-audit.csv), [manifest publikacji](../benchmarks/final-v1/propagation-test-sources.json).
"""
    report_path = ROOT / "docs/results/FINAL_PROPAGACJA_TEST.md"
    report_path.write_text(report)
    proof = {
        "run_sha256": sha256(source / "run.json"),
        "partitions": manifests,
        "publisher_sha256": sha256(Path(__file__)),
        "files": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in [
                report_path,
                figure,
                *[out / ("propagation-test-" + n + ".csv") for n in tables],
            ]
        },
    }
    (out / "propagation-test-sources.json").write_text(
        json.dumps(proof, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/gps-propagation-test",
    )
    publish(parser.parse_args().source)
