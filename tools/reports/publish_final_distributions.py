"""Publikuje rozkłady opóźnień TEST, oddzielając realizacje od średnich prognoz."""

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

METRICS = [
    "median_delay_s",
    "q90_delay_s",
    "q99_delay_s",
    "q90_abs_delay_s",
    "q99_abs_delay_s",
    "early_pct",
    "early_over1min_pct",
    "late_over5min_pct",
    "late_over10min_pct",
]
LABELS = {
    "gps": "GPS",
    "schedule": "Rozkład",
    "ar": "AR",
    "empirical": "Empiryczny",
    "m3": "Pełny DES",
    "no_u": "DES bez wspólnych\nzakłóceń",
    "no_chains": "DES bez przekazywania\nmiędzy kursami",
}


def validate_tables(frame, replications, seeds):
    """Odrzuca braki siatki modeli, powtórzeń, liczebności i metryk."""
    variants = set(LABELS) - {"gps"}
    routes = frame.route_id.unique()
    expected = {(r, "gps", "observed") for r in routes}
    expected |= {
        (r, v, p)
        for r in routes
        for v in variants
        for p in ("predictive", "mean_forecast")
    }
    actual = list(
        frame[["route_id", "variant", "representation"]].itertuples(
            index=False, name=None
        )
    )
    if (
        len(actual) != len(set(actual))
        or set(actual) != expected
        or "__all__" not in routes
    ):
        raise ValueError("niepełna siatka rozkładów")
    expected_rep = {(r, v, s) for r in routes for v in variants for s in seeds}
    actual_rep = list(
        replications[["route_id", "variant", "replication"]].itertuples(
            index=False, name=None
        )
    )
    if len(actual_rep) != len(set(actual_rep)) or set(actual_rep) != expected_rep:
        raise ValueError("niepełna siatka replikacji")
    for table in (frame, replications):
        if not np.isfinite(table[METRICS].to_numpy(dtype=float)).all():
            raise ValueError("nieskończone metryki")
        for col in [c for c in METRICS if c.endswith("pct")]:
            if not table[col].between(0, 100).all():
                raise ValueError("odsetek poza zakresem")
    gps_counts = frame.loc[frame.variant.eq("gps")].set_index("route_id").n_arrivals
    if (gps_counts <= 0).any() or gps_counts.drop("__all__").sum() != gps_counts[
        "__all__"
    ]:
        raise ValueError("niepoprawne liczebności GPS")
    for table in (frame, replications):
        n = table.route_id.map(gps_counts).to_numpy(dtype=int)
        multiplier = (
            np.where(table.representation.eq("predictive"), len(seeds), 1)
            if "representation" in table
            else np.ones(len(table), dtype=int)
        )
        if not np.array_equal(
            table.n_arrivals.to_numpy(dtype=int), n
        ) or not np.array_equal(table.n_values.to_numpy(dtype=int), n * multiplier):
            raise ValueError("niezgodna liczebność mieszaniny")


def summarize(frame):
    """Średnie dobowe z równą wagą dni; brakujące linie mają jawne wsparcie."""
    groups = {
        "ordinary": frame.cohort.eq("test"),
        "weekday": frame.cohort.eq("test")
        & pd.to_datetime(frame.day).dt.dayofweek.lt(5),
        "weekend": frame.cohort.eq("test")
        & pd.to_datetime(frame.day).dt.dayofweek.ge(5),
        "special": frame.cohort.eq("special_test"),
    }
    parts = []
    for group, mask in groups.items():
        sub = frame.loc[mask]
        keys = ["route_id", "variant", "representation"]
        means = sub.groupby(keys)[METRICS].mean()
        support = sub.groupby(keys).agg(
            n_days=("day", "nunique"), n_arrivals=("n_arrivals", "sum")
        )
        parts.append(means.join(support).reset_index().assign(group=group))
    return pd.concat(parts, ignore_index=True)


def publish(source):
    """Sprawdza osiem dób i zapisuje tabele, wykres oraz raport końcowego TEST."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    frames, reps, checks, coverage, manifests = [], [], [], [], {}
    for day, cohort in contract["days"].items():
        if not completed_partition(source, day):
            raise ValueError("brak ukończonej doby " + day)
        path = source / "partitions" / day
        frame = pd.read_parquet(path / "distributions.parquet")
        rep = pd.read_parquet(path / "replications.parquet")
        validate_tables(frame, rep, contract["seeds"])
        for table in (frame, rep):
            if not table.day.eq(day).all() or not table.cohort.eq(cohort).all():
                raise ValueError("niezgodna doba lub kohorta")
        check = pd.read_parquet(path / "reproduction.parquet")
        n = int(
            frame.loc[
                frame.route_id.eq("__all__") & frame.variant.eq("gps"), "n_arrivals"
            ].iloc[0]
        )
        if (
            len(check) != 1
            or not np.isfinite(check.max_error_s.to_numpy(float)).all()
            or not check.max_error_s.between(0, 1e-6).all()
            or int(check.n_arrivals.iloc[0]) != n
            or int(check.n_models.iloc[0]) != 6
            or int(check.n_seeds.iloc[0]) != len(contract["seeds"])
        ):
            raise ValueError("niepotwierdzona zgodność z głównym TEST")
        cov = pd.read_parquet(path / "coverage.parquet")
        if cov.route_id.duplicated().any() or cov.n_gps.sum() != n:
            raise ValueError("niezgodne pokrycie")
        positive = cov.loc[cov.n_gps.gt(0)].set_index("route_id").n_gps.sort_index()
        observed_n = (
            frame.loc[frame.variant.eq("gps") & ~frame.route_id.eq("__all__")]
            .set_index("route_id")
            .n_arrivals.sort_index()
        )
        if not positive.index.equals(observed_n.index) or not np.array_equal(
            positive.to_numpy(dtype=int), observed_n.to_numpy(dtype=int)
        ):
            raise ValueError("niezgodne pokrycie linii")
        frames.append(frame)
        reps.append(rep)
        checks.append(check.assign(day=day))
        coverage.append(cov.assign(day=day, cohort=cohort))
        manifests[day] = sha256(path / "snapshot.json")
    reference_path = source.parent / "comparison-test/run.json"
    reference = json.loads(reference_path.read_text())["identity"]
    if (
        sha256(reference_path) != contract["reference_run_sha256"]
        or reference["days"] != contract["days"]
        or reference["seeds"] != contract["seeds"]
        or len(contract["seeds"]) != 30
        or set(contract["variants"]) != set(LABELS) - {"gps"}
    ):
        raise ValueError("niezgodna tożsamość głównego TEST")
    daily = pd.concat(frames, ignore_index=True)
    summary = summarize(daily)
    whole = summary.loc[summary.route_id.eq("__all__")].copy()
    gps = whole.loc[whole.variant.eq("gps"), ["group", *METRICS]].set_index("group")
    gaps = whole.loc[~whole.variant.eq("gps")].copy()
    for metric in METRICS:
        gaps[metric] -= gaps.group.map(gps[metric])
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    tables = {
        "daily": daily,
        "summary": summary,
        "wholecity": whole,
        "gaps": gaps,
        "replications": pd.concat(
            [rep.loc[rep.route_id.eq("__all__")] for rep in reps], ignore_index=True
        ),
        "reproduction": pd.concat(checks, ignore_index=True),
        "coverage": pd.concat(coverage, ignore_index=True),
    }
    for name, table in tables.items():
        table.to_csv(out / ("distributions-" + name + ".csv"), index=False)
    main = (
        whole.loc[
            whole.group.eq("ordinary") & ~whole.representation.eq("mean_forecast")
        ]
        .set_index("variant")
        .reindex(LABELS)
    )
    fig, axes = plt.subplots(2, 1, figsize=(12, 9), sharex=True, layout="constrained")
    x = np.arange(len(LABELS))
    for offset, col, label in [
        (-0.18, "q90_abs_delay_s", "P90"),
        (0.18, "q99_abs_delay_s", "P99"),
    ]:
        bars = axes[0].bar(x + offset, main[col] / 60, width=0.34, label=label)
        axes[0].bar_label(bars, fmt="%.1f", fontsize=9, padding=3)
    axes[0].set_ylabel("Bezwzględne odchylenie od rozkładu [min]")
    axes[0].set_title("Skala dużych odchyleń - zwykłe doby TEST")
    for offset, col, label in [
        (-0.25, "late_over5min_pct", "Spóźnienie >5 min"),
        (0, "late_over10min_pct", "Spóźnienie >10 min"),
        (0.25, "early_over1min_pct", "Przed czasem >1 min"),
    ]:
        bars = axes[1].bar(x + offset, main[col], width=0.24, label=label)
        axes[1].bar_label(bars, fmt="%.1f", fontsize=8, padding=3)
    axes[1].set_ylabel("Przyjazdy [%]")
    axes[1].set_xticks(x, list(LABELS.values()), fontsize=9)
    for ax in axes:
        ax.legend(loc="upper left", bbox_to_anchor=(0, 1.01), ncols=3, fontsize=9)
        ax.margins(y=0.24)
        ax.grid(axis="y", alpha=0.2)
        ax.set_axisbelow(True)
    figure = ROOT / "docs/figures/final-v1/test-delay-distributions.png"
    fig.savefig(figure, dpi=160)
    plt.close(fig)
    lines = []
    for variant, row in main.iterrows():
        label = LABELS[variant].replace("\n", " ")
        values = [
            row[c]
            for c in (
                "median_delay_s",
                "q90_abs_delay_s",
                "q99_abs_delay_s",
                "late_over5min_pct",
                "late_over10min_pct",
                "early_over1min_pct",
            )
        ]
        lines.append(
            "| "
            + label
            + " | "
            + " | ".join(f"{v:.1f}".replace(".", ",") for v in values)
            + " |"
        )
    group_lines = []
    for group, label in [
        ("weekday", "Zwykłe robocze"),
        ("weekend", "Weekendy"),
        ("special", "Nietypowe"),
    ]:
        selected = whole.loc[
            whole.group.eq(group)
            & (
                (whole.variant.eq("gps"))
                | (whole.variant.eq("m3") & whole.representation.eq("predictive"))
            )
        ].set_index("variant")
        for variant in ("gps", "m3"):
            row = selected.loc[variant]
            values = [
                row.q90_abs_delay_s,
                row.q99_abs_delay_s,
                row.late_over10min_pct,
                row.early_over1min_pct,
            ]
            group_lines.append(
                "| "
                + label
                + " | "
                + str(int(row.n_days))
                + " | "
                + LABELS[variant]
                + " | "
                + " | ".join(f"{v:.1f}".replace(".", ",") for v in values)
                + " |"
            )
    full, obs = main.loc["m3"], main.loc["gps"]
    mean_full = whole.loc[
        whole.group.eq("ordinary")
        & whole.variant.eq("m3")
        & whole.representation.eq("mean_forecast")
    ].iloc[0]
    n_ordinary = f"{int(main.loc['gps', 'n_arrivals']):,}".replace(",", " ")
    ordinary_days = sorted(d for d, c in contract["days"].items() if c == "test")
    ordinary_text = ", ".join(ordinary_days)
    weekday_n = sum(pd.Timestamp(day).dayofweek < 5 for day in ordinary_days)
    report = f"""# Rozkłady opóźnień w końcowym TEST

Czy model odtwarza także duże spóźnienia i przyjazdy przed czasem? Błąd średniej prognozy względem GPS nie odpowiada na to pytanie: uśrednianie wielu losowań zmniejsza rozrzut. Dlatego na tych samych przyjazdach co w [głównej ocenie TEST](FINAL_TEST_MODELI.md) porównaliśmy rozkłady pojedynczych realizacji sześciu modeli z GPS.

## Dane i sposób porównania

Zwykłe doby TEST ({ordinary_text}) obejmują {n_ordinary} przyjazdów GPS w {weekday_n} dobach roboczych i {len(ordinary_days) - weekday_n} weekendowych. Osobno oceniamy 10-12 listopada jako doby nietypowe. Wszystkie modele korzystają z identycznego wsparcia GPS w danej dobie; brak obserwacji nie jest zerowym opóźnieniem. Symulujemy pełną sieć i pełne obiegi. Parametry, wybór modelu i seedy 60101-60130 pozostają zgodne z zamrożeniem przed TEST, bez ponownego dopasowania.

Dla modelu łączymy opóźnienia wszystkich ocenialnych przyjazdów z 30 realizacji w danej dobie, nadając równą wagę każdej parze przyjazd/realizacja. GPS zawiera jedną wartość opóźnienia na oceniany przyjazd. Trzydzieści losowań nie oznacza trzydziestokrotnie większej liczby niezależnych obserwacji rzeczywistości. Oddzielnie zapisujemy rozkład średniej prognozy na przyjazd (`mean_forecast`), który służy innemu pytaniu i nie zastępuje rozkładu realizacji (`predictive`).

Tabela i wykres pokazują średnie statystyk dobowych, z równą wagą zwykłych dób. P90/P99 oznaczają tutaj średnią dobowych percentyli bezwzględnego odchylenia od rozkładu, a nie percentyl po połączeniu całego miesiąca. Mediana dotyczy podpisanego opóźnienia: wynik ujemny oznacza przyjazd przed czasem. Progi są ścisłe: >300 s, >600 s oraz <-60 s.

## Cała sieć - zwykłe doby

![Duże odchylenia i przekroczenia progów](../figures/final-v1/test-delay-distributions.png)

| Wariant | Mediana opóźnienia [s] | P90 bezwzględne [s] | P99 bezwzględne [s] | Spóźnienie >5 min [%] | Spóźnienie >10 min [%] | Przed czasem >1 min [%] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(lines)}

Pełny DES ma P90 bezwzględnego odchylenia {full.q90_abs_delay_s:.1f} s wobec {obs.q90_abs_delay_s:.1f} s w GPS oraz P99 {full.q99_abs_delay_s:.1f} s wobec {obs.q99_abs_delay_s:.1f} s. Odsetek spóźnień ponad 10 minut wynosi {full.late_over10min_pct:.1f}% wobec {obs.late_over10min_pct:.1f}%. To ocena zgodności rozkładu; mniejsza modelowa wartość nie oznacza automatycznie lepszego dopasowania. Rozkład jazdy ma z definicji zerowe odchylenie względem siebie i jest tu punktem odniesienia, nie modelem losowego rozrzutu.

Wyraźną rozbieżnością są przyjazdy ponad minutę przed planem: pełny DES daje {full.early_over1min_pct:.1f}%, a GPS {obs.early_over1min_pct:.1f}%. Model nie odtwarza więc dobrze asymetrii między spóźnieniami a przyjazdami przed czasem. Mierzony jest czas przyjazdu; z tej tabeli nie wynika, czy autobus odjechał z przystanku przed planem. Model czeka do planowej godziny odjazdu na początku każdego kursu, bez dodatkowego czekania na przystankach pośrednich.

## Dni robocze, weekendy i doby nietypowe

Wynik całej sieci zależy od dnia, dlatego poniżej rozdzielamy grupy. Każdy wiersz pozostaje średnią statystyk dobowych; liczba dni jest podana obok wyniku. Do trzech dób nietypowych należą dni wokół 11 listopada, ocenione oddzielnie od zwykłego TEST.

| Grupa | Doby | Wariant | P90 bezwzględne [s] | P99 bezwzględne [s] | Spóźnienie >10 min [%] | Przed czasem >1 min [%] |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
{chr(10).join(group_lines)}

Dla porównania P90 bezwzględnego odchylenia średniej prognozy pełnego DES na zwykłych dobach wynosi {mean_full.q90_abs_delay_s:.1f} s, a mieszaniny realizacji {full.q90_abs_delay_s:.1f} s. Ta różnica wynika z definicji: średnia 30 prognoz wygładza losowy rozrzut. Sama poprawa błędu średniej prognozy nie potwierdza więc dopasowania rozkładu.

## Znaczenie wariantów i ograniczenia

Pełny DES uwzględnia losowe czasy jazdy, wspólne zakłócenia i przekazywanie opóźnienia między kursami pojazdu. Wariant `no_u` wyłącza wspólne zakłócenia odcinków, zachowując pozostałe składniki, w tym efekt doby. Wariant `no_chains` wyłącza przekazywanie między kursami. AR rekurencyjnie korzysta z własnej wcześniejszej prognozy opóźnienia; model empiryczny losuje zmiany z banku CALIB. Żaden wariant nie wykorzystuje ocenianego GPS do prognozowania.

Porównania dni roboczych (2), weekendów (3) i dni nietypowych (3) są w tabelach źródłowych; tak małe grupy nie uzasadniają wniosków o stabilności sezonowej. Wiersze linii zawierają liczbę dni i przyjazdów, ponieważ pokrycie GPS jest nierówne. Wyniki odnoszą się do obserwowanych przyjazdów autobusów i nie dowodzą reprezentatywności wszystkich kursów. Nie obcięto skrajnych realizacji. Pełne statystyki pojedynczych realizacji według linii pozostają w lokalnych niezmiennych partycjach; publiczna tabela realizacji obejmuje agregaty całej sieci. Rozkład marginalny nie opisuje jeszcze współzależności opóźnień na wspólnych odcinkach ani niepewności dopasowanych parametrów.

## Odtwarzalność

Każda doba przechodzi kontrolę zgodności liczebności, MAE, RMSE i obciążenia ze wszystkimi liniami, sześcioma modelami i 30 seedami głównego TEST, również dla średniej prognozy. Tolerancja wynosi 0,000001 s. Publikacja odmawia pracy z brakującą lub uszkodzoną partycją.

Uruchomienie: `uv run python tools/calibration/run_final_distributions.py --jobs 2`, następnie `uv run python tools/reports/publish_final_distributions.py`. Niezmienne wyniki lokalne: `data/processed/final-v1/comparison-distributions-test-v2`. Manifest i sumy kontrolne publikacji: [distributions-sources.json](../benchmarks/final-v1/distributions-sources.json).

W tabeli różnic wartości dodatnie oznaczają większą statystykę modelu niż GPS. Różnice kolumn z odsetkami są w punktach procentowych; różnice czasów pozostają w sekundach.

[Tabele dobowe](../benchmarks/final-v1/distributions-daily.csv), [grupy dni i linie](../benchmarks/final-v1/distributions-summary.csv), [cała sieć](../benchmarks/final-v1/distributions-wholecity.csv), [różnice model minus GPS](../benchmarks/final-v1/distributions-gaps.csv), [pojedyncze realizacje całej sieci](../benchmarks/final-v1/distributions-replications.csv), [kontrola zgodności TEST](../benchmarks/final-v1/distributions-reproduction.csv), [pokrycie GPS](../benchmarks/final-v1/distributions-coverage.csv).
"""
    report_path = ROOT / "docs/results/FINAL_ROZKLADY_OPOZNIEN.md"
    report_path.write_text(report)
    sources = {
        "run_sha256": sha256(source / "run.json"),
        "partitions": manifests,
        "publisher_sha256": sha256(Path(__file__)),
        "files": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in [
                report_path,
                figure,
                *[out / ("distributions-" + n + ".csv") for n in tables],
            ]
        },
    }
    (out / "distributions-sources.json").write_text(
        json.dumps(sources, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/comparison-distributions-test-v2",
    )
    publish(parser.parse_args().source)
