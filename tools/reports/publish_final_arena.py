"""Publikuje pełną końcową serię DES linii do Areny, bez zastępowania braków zerami."""

import argparse
import json
from itertools import product
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.scenarios.new_line_runner import RELATIONS
from krakbus.validation.artifacts import completed_partition

matplotlib.use("Agg")
from matplotlib import pyplot as plt

NAMES = {
    "10065": "Miasteczko Studenckie AGH 01",
    "10064": "Miasteczko Studenckie AGH 02",
    "7426": "Plac Inwalidów 03",
    "9916": "Plac Inwalidów 04",
    "11514": "Arena Al. Pokoju 03",
}
BUNDLES = {
    "frequent": "Grupa częstych linii",
    "139": "Parametry linii 139",
    "124": "Parametry linii 124",
}


def strict_mean(values):
    """Pozostawia brak, jeśli choć jedna wymagana jednostka nie ma miary."""
    return values.mean() if values.notna().all() else np.nan


def publish(source):
    """Wymaga całej serii full i sprawdzonych trajektorii wszystkich oryginałów."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    if contract.get("mode") != "full":
        raise ValueError("publikacja wymaga serii full")
    days, seeds, settings = contract["days"], contract["seeds"], contract["settings"]
    checks = json.loads((source / "checks.json").read_text())
    parts = {
        key
        for day in days
        for key in ["plans-" + day, *(f"{day}-s{seed}" for seed in seeds)]
    }
    if (
        not checks.get("complete")
        or set(checks.get("partitions", [])) != parts
        or checks.get("run_sha256") != sha256(source / "run.json")
    ):
        raise ValueError("niekompletny kontrakt wyników")
    for key in parts:
        if not completed_partition(source, key):
            raise ValueError("brak partycji " + key)
    variants = [("baseline", 0, "shared")]
    for headway in settings["headways_s"]:
        variants += [
            ("strengthening", headway, "shared"),
            *(("new_line", headway, bundle) for bundle in settings["model_bundles"]),
        ]
    metrics, audits, resources = [], [], []
    audit_keys = ["day", "seed", "offer", "headway_s", "model"]
    metric_keys = audit_keys + ["relation", "state"]
    for day in days:
        resources.append(
            pd.read_parquet(
                source / "partitions" / ("plans-" + day) / "resources.parquet"
            )
        )
        for seed in seeds:
            folder = source / "partitions" / f"{day}-s{seed}"
            metrics.append(pd.read_parquet(folder / "metrics.parquet"))
            audits.append(pd.read_parquet(folder / "audit.parquet"))
    metrics = pd.concat(metrics, ignore_index=True)
    audits = pd.concat(audits, ignore_index=True)
    expected_audit = pd.MultiIndex.from_tuples(
        [
            (day, seed, *variant)
            for day, seed, variant in product(days, seeds, variants)
        ],
        names=audit_keys,
    )
    actual_audit = pd.MultiIndex.from_frame(audits[audit_keys])
    if actual_audit.has_duplicates or not actual_audit.sort_values().equals(
        expected_audit.sort_values()
    ):
        raise ValueError("niekompletna siatka przebiegów")
    relations = [f"{a}>{b}" for a, b in RELATIONS]
    expected = pd.MultiIndex.from_tuples(
        [
            (*key, relation, state)
            for key, relation, state in product(
                expected_audit.tolist(), relations, ["scheduled", "realized"]
            )
        ],
        names=metric_keys,
    )
    actual = pd.MultiIndex.from_frame(metrics[metric_keys])
    if actual.has_duplicates or not actual.sort_values().equals(expected.sort_values()):
        raise ValueError("niekompletna siatka relacji")
    if (audits.original_error_s > 1e-6).any() or audits[
        ["travel_violations", "turnaround_violations"]
    ].to_numpy().any():
        raise ValueError("naruszenie chronologii lub zmienione trajektorie oryginału")
    if not np.isfinite(audits.select_dtypes("number").to_numpy()).all():
        raise ValueError("nieokreślony audyt")
    columns = ["W_s", "CV", "n_departures", "n_headways", "coverage_s", "p90_headway_s"]
    if not np.isfinite(metrics.loc[metrics.n_headways.gt(0), "W_s"]).all():
        raise ValueError("brak miary dla dostępnych odstępów")
    grouping = ["offer", "headway_s", "model", "relation", "state"]
    daily = metrics.groupby(["day", *grouping], as_index=False)[columns].agg(
        strict_mean
    )
    overall = daily.groupby(grouping, as_index=False)[columns].agg(strict_mean)
    draws = np.random.default_rng(settings["bootstrap_seed"]).integers(
        0, len(days), (settings["bootstrap_resamples"], len(days))
    )
    intervals = []
    for labels, group in daily.groupby(grouping):
        values = group.set_index("day").reindex(days).W_s.to_numpy(float)
        low, high = (
            np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
            if np.isfinite(values).all()
            else (np.nan, np.nan)
        )
        intervals.append(
            dict(zip(grouping, labels, strict=True))
            | {"W_s_low": low, "W_s_high": high}
        )
    overall = overall.merge(pd.DataFrame(intervals), on=grouping, validate="one_to_one")
    resources = pd.concat(resources, ignore_index=True)
    costs = resources.groupby(["offer", "headway_s"], as_index=False)[
        [
            "added_courses",
            "blocks",
            "peak_vehicles",
            "occupied_hours",
            "in_service_hours",
            "turn_hours",
        ]
    ].mean()
    matched = resources.loc[resources.offer.eq("strengthening")]
    if (
        not matched.budget_matched.all()
        or (matched.relative_mismatch > settings["budget_tolerance"] + 1e-9).any()
    ):
        raise ValueError("nieporównywalny koszt wzmocnienia")
    table = ROOT / "docs/benchmarks/final-v1"
    table.mkdir(parents=True, exist_ok=True)
    daily.to_csv(table / "arena-direct-daily.csv", index=False)
    overall.to_csv(table / "arena-direct-summary.csv", index=False)
    resources.to_csv(table / "arena-resources-daily.csv", index=False)
    costs.to_csv(table / "arena-resources-summary.csv", index=False)
    realized = overall.loc[overall.state.eq("realized")]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5), sharey=True)
    for ax, relation, title in zip(
        axes,
        ["10065>11514", "11514>10064"],
        ["Miasteczko AGH -> Arena", "Arena -> Miasteczko AGH"],
        strict=True,
    ):
        for bundle, label in BUNDLES.items():
            rows = realized.loc[
                realized.offer.eq("new_line")
                & realized.relation.eq(relation)
                & realized.model.eq(bundle)
            ].sort_values("headway_s")
            ax.plot(rows.headway_s / 60, rows.W_s / 60, "o-", label=label)
            ax.fill_between(
                rows.headway_s / 60, rows.W_s_low / 60, rows.W_s_high / 60, alpha=0.12
            )
        ax.set(
            title=title,
            xlabel="Planowy odstęp odjazdów nowej linii [min]",
            xticks=[10, 15, 20],
        )
        ax.grid(alpha=0.25)
    axes[0].set_ylabel("Miara oczekiwania z pełnych odstępów [min]")
    axes[0].legend(fontsize=8)
    fig.suptitle("Hipotetyczna linia do Areny: częstotliwość i transfer parametrów")
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/arena-direct-wait.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)

    def f(value):
        return f"{value:.1f}".replace(".", ",") if pd.notna(value) else "brak"

    report = [
        "# Końcowa symulacja hipotetycznej linii do Areny",
        "",
        "Porównaliśmy nową linię Przybyszewskiego - Miasteczko Studenckie AGH - Arena z niezmienioną ofertą oraz wzmocnieniem linii 139/124 przy podobnej zajętości pojazdów. Nowa linia odjeżdża co 10, 15 albo 20 minut, w oknie 07:00-19:00. Dla każdej częstotliwości sprawdziliśmy transfer parametrów grupy częstych linii oraz indywidualnych modeli 139 i 124. To trzy założenia dla nieistniejącej linii, której własnych danych GPS nie mamy.",
        "",
        "Profile planowej jazdy i postoju pochodzą z 19 dób CALIB. Model DES został wybrany przed TEST. Zachowaliśmy uzgodnioną geometrię i słupki, a nową linię obsługuje osobna flota. Między kursami dodatkowych pojazdów zaplanowaliśmy minimum sześć minut obrotu. Wzmocnienie 139/124 dobrano z tolerancją kosztu 5% osobno dla każdej doby i częstotliwości.",
        "",
        "Seria obejmuje "
        + ", ".join(days)
        + f", po {len(seeds)} sparowanych powtórzeń i 13 wariantach, łącznie {len(audits)} przebiegów. Losowania oryginalnych zdarzeń są wspólne między ofertami. Kontrola potwierdziła zgodność trajektorii wszystkich zachowanych kursów z baseline do tolerancji 0,000001 s, a także minimalne czasy jazdy i obrotu. Parametrów nie dostrajano na podstawie tych wyników.",
        "",
        "## Co pokazują miary",
        "",
        "Oceniamy wyłącznie bezpośrednie przejazdy między wskazanymi słupkami, bez przesiadek. Miara oczekiwania W jest sumą kwadratów odstępów podzieloną przez podwojoną sumę odstępów. Odpowiada równomiernemu przychodzeniu pomiędzy pierwszym i ostatnim dostępnym odjazdem w oknie. Nie obejmuje uciętych odstępów na jego brzegach; tabele zawierają czas pokrycia i liczbę odjazdów.",
        "",
        "Miara nie jest czasem podróży od drzwi do drzwi. Nie uwzględnia dojść, przesiadek ani przejazdu tramwajem. Gdy oferta nie ma bezpośredniego połączenia danej pary słupków, zapisujemy brak, zamiast zera lub nieskończonego oczekiwania. Doby mają równe wagi, a brak wymaganej miary pozostaje jawny.",
        "",
        "![Miara oczekiwania dla nowej linii w dwóch kierunkach](../figures/final-v1/arena-direct-wait.png)",
        "",
        "Pas pokazuje 95% przedział bootstrapowy z losowania całych dób, przy zachowaniu tych samych wylosowanych dni dla wszystkich wariantów. Opisuje zmienność w tej próbie, nie stabilność sezonową.",
        "",
        "## Oferta bezpośrednia przy odjazdach co 15 minut",
        "",
        "Tabela pokazuje wariant parametrów grupy częstych linii. Wzmocnienie zachowuje własne trasy 139 i 124, dlatego może poprawiać ofertę na fragmentach bez tworzenia jednej bezpośredniej relacji przez całą trasę. Brak nie oznacza, że pasażer nie może dojechać z przesiadką.",
        "",
        "| Relacja | Baseline W [min] | Wzmocnienie W [min] | Nowa linia W [min] | Odjazdy nowej oferty [na dobę] |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for relation in relations:
        subset = realized.loc[realized.relation.eq(relation)]

        def value(offer, column, subset=subset):
            rows = subset.loc[subset.offer.eq(offer)]
            if offer != "baseline":
                rows = rows.loc[rows.headway_s.eq(900)]
            if offer == "new_line":
                rows = rows.loc[rows.model.eq("frequent")]
            return float(rows.iloc[0][column])

        a, b = relation.split(">")
        report.append(
            f"| {NAMES[a]} -> {NAMES[b]} | {f(value('baseline', 'W_s') / 60)} | {f(value('strengthening', 'W_s') / 60)} | {f(value('new_line', 'W_s') / 60)} | {f(value('new_line', 'n_departures'))} |"
        )
    report += [
        "",
        "## Planowy koszt dodatkowej oferty",
        "",
        "Zajętość obejmuje czas między początkiem i końcem obiegów, łącznie z obrotem. Nie obejmuje dojazdów do zajezdni, dyżuru poza obiegiem ani kosztu finansowego. Liczby są średnimi po zwykłych dobach TEST.",
        "",
        "| Odstęp nowej linii [min] | Nowa linia [pojazdogodziny/dobę] | Wzmocnienie [pojazdogodziny/dobę] | Szczyt floty nowej linii [pojazdy] |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for headway in sorted(settings["headways_s"]):
        rows = costs.loc[costs.headway_s.eq(headway)].set_index("offer")
        report.append(
            f"| {headway // 60} | {f(rows.loc['new_line', 'occupied_hours'])} | {f(rows.loc['strengthening', 'occupied_hours'])} | {f(rows.loc['new_line', 'peak_vehicles'])} |"
        )
    report += [
        "",
        "## Zakres wniosków",
        "",
        "To warunkowa ocena działania zaprojektowanej oferty w modelu. Nie prognozuje liczby pasażerów, zapełnienia, przychodów ani skutków dla ruchu samochodów. Wyniki dotyczą sprawdzonych rozkładów. Ocena reprezentatywności wymagałaby porównania z innymi okresami. Historyczne porównanie podróży Studio-Arena z dojściami i przesiadkami jest osobną analizą; tych miar nie należy z nim utożsamiać.",
        "",
        "[Wyniki relacji według doby](../benchmarks/final-v1/arena-direct-daily.csv), [pełne podsumowanie](../benchmarks/final-v1/arena-direct-summary.csv), [koszty dobowe](../benchmarks/final-v1/arena-resources-daily.csv). Przedziały z prób technicznych nie są końcową oceną niepewności.",
        "",
    ]
    path = ROOT / "docs/results/FINAL_LINIA_ARENA.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(report))
    proof = {
        "source": str(source.relative_to(ROOT)),
        "run_sha256": sha256(source / "run.json"),
        "checks_sha256": sha256(source / "checks.json"),
        "producer_sha256": sha256(Path(__file__)),
        "simulations": len(audits),
        "metrics_rows": len(metrics),
        "days": days,
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "arena-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/scenario-arena-full",
    )
    publish(parser.parse_args().source.resolve())
