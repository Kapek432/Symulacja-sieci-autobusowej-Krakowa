"""Odtwarza publikację rankingów z zamrożonych wskaźników, bez Git i przeliczania planu."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition

matplotlib.use("Agg")
from matplotlib import pyplot as plt

HELPER = ROOT / "tools/network_experiments/disruption_sensitivity.py"


def verify_historical_helper(historical):
    """Sprawdza zgodność skryptu po uwzględnieniu zmiany ścieżki konfiguracji."""
    expected = historical.replace(
        b'Path("configs/experiments/m6_20261107")',
        b'Path("configs/experiments/city-20261107")',
    )
    if HELPER.read_bytes() != expected:
        raise ValueError("zmieniony wzór rankingu względem zapisanego planu")


def rank_correlation(predicted, actual):
    """Zwraca Spearmana ze średnimi rangami remisów; stałe rankingi dają NaN."""
    pred = pd.Series(predicted).rank()
    obs = pd.Series(actual).rank()
    if pred.nunique() <= 1 or obs.nunique() <= 1:
        return np.nan
    return float(pred.corr(obs))


def run(root):
    """Weryfikuje zapisany plan i publikuje te same rankingi z jego prognoz."""
    source = root / "scenario-disruptions"
    contract = json.loads((source / "run.json").read_text())["identity"]
    plan = root / "diagnostics-rankings-plan"
    verify_snapshot(plan)
    frozen_formula = plan / "formula.py"
    verify_historical_helper(frozen_formula.read_bytes())
    predictors = pd.read_parquet(plan / "predictors.parquet")
    if not completed_partition(source, "summary"):
        raise ValueError("brak efektów DES")
    actual = pd.read_parquet(source / "partitions/summary/daily.parquet")
    cases = predictors.merge(
        actual[["day", "id", "dose_s", "downstream_trips"]],
        on=["day", "id", "dose_s"],
        validate="one_to_one",
    )
    if len(cases) != len(contract["days"]) * len(contract["locations"]) * len(
        contract["doses_s"]
    ):
        raise ValueError("niekompletne porównanie")
    scores = []
    for (day, dose), group in cases.groupby(["day", "dose_s"]):
        scores.append(
            {
                "day": day,
                "dose_s": dose,
                "frequency_rho": rank_correlation(
                    group.frequency, group.downstream_trips
                ),
                "reserve_rho": rank_correlation(group.reserve, group.downstream_trips),
            }
        )
    scores = pd.DataFrame(scores)
    avg = scores.groupby("dose_s", as_index=False).agg(
        frequency_rho=("frequency_rho", "mean"),
        reserve_rho=("reserve_rho", "mean"),
        frequency_days=("frequency_rho", "count"),
        reserve_days=("reserve_rho", "count"),
    )
    table = ROOT / "docs/benchmarks/final-v1"
    cases.to_csv(table / "rankings-cases.csv", index=False)
    scores.to_csv(table / "rankings-daily.csv", index=False)
    avg.to_csv(table / "rankings-summary.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 4.4))
    for metric, label, color, shift in [
        ("frequency_rho", "Liczba przejazdów", "#888888", -0.15),
        ("reserve_rho", "Przerwy i obiegi", "#126e82", 0.15),
    ]:
        ax.plot(avg.dose_s / 60, avg[metric], "o-", label=label, color=color)
        ax.scatter(
            scores.dose_s / 60 + shift, scores[metric], color=color, alpha=0.35, s=20
        )
    ax.set(
        xlabel="Dodatkowy czas jazdy [min]",
        ylabel="Korelacja rang Spearmana",
        xticks=[2, 5, 10],
        ylim=(-1.05, 1.05),
        title="Czy rozkład wskazuje lokalizacje z większym skutkiem pośrednim?",
    )
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/disruption-rankings.png"
    fig.savefig(figure, dpi=170)
    plt.close(fig)
    report = [
        "# Rankingi podatności odcinków na zakłócenia",
        "",
        "Sprawdziliśmy, czy z samego rozkładu można uporządkować sześć ustalonych lokalizacji podobnie jak według liczby kolejnych opóźnionych kursów w DES. Dla każdego dnia i dawki 2/5/10 min porównujemy dwa wcześniej istniejące wskaźniki. Pierwszy to liczba przejazdów odcinka w oknie 16:30-17:00. Drugi przenosi dodatkowe opóźnienie po planowych obiegach, odejmując nieujemne przerwy i dodając dawkę za każdy przejazd utrudnionego odcinka; liczy dalsze kursy z co najmniej 60 s opóźnienia.",
        "",
        "Wzór drugiego wskaźnika zachowano dokładnie z historycznej implementacji bdc80c3d, sprzed końcowej serii. Nie dostrajaliśmy go do nowych efektów. Wartości dla nowych rozkładów przeliczono już po udostępnieniu końcowych wyników; jest to retrospektywne sprawdzenie stałej heurystyki, a nie nowy prospektywnie zamrożony eksperyment. Predyktory GTFS zapisano oddzielnie od efektów DES.",
        "",
        "Efekt DES to średnia liczba kolejnych kursów z dodatkowym opóźnieniem co najmniej 60 s, po 30 sparowanych seedach na dobę. Korelację rang liczymy osobno dla każdej doby i dawki, po sześciu lokalizacjach. Remisy dostają średnie rangi, a stały ranking ma brak korelacji, zamiast zera.",
        "",
        "![Zgodność rankingów z końcowymi skutkami DES](../figures/final-v1/disruption-rankings.png)",
        "",
        "Punkty pokazują poszczególne doby, linie średnią z ocenialnych korelacji. Liczbę ocenialnych dób podano w tabeli. Nie jest to korelacja po wszystkich kursach ani ocena całej sieci. Wyższa wartość oznacza lepszą zgodność kolejności lokalizacji z wynikami tego modelu.",
        "",
        "| Dawka [min] | Liczba przejazdów: średnia rho | Przerwy i obiegi: średnia rho | Ocenialne doby wskaźnika obiegów |",
        "| ---: | ---: | ---: | ---: |",
    ]
    for row in avg.itertuples():
        report.append(
            f"| {row.dose_s // 60} | {row.frequency_rho:.3f} | {row.reserve_rho:.3f} | {row.reserve_days} |".replace(
                "nan", "brak (stały ranking)"
            )
        )
    results = []
    for row in avg.itertuples():
        dose = row.dose_s // 60
        if row.reserve_days == 0:
            results.append(
                f"Przy dawce {dose} min wskaźnik przerw i obiegów daje stały ranking we wszystkich dobach."
            )
        else:
            results.append(
                f"Przy dawce {dose} min jego średnia korelacja wynosi {row.reserve_rho:.3f} w {row.reserve_days} z {len(contract['days'])} dób."
            )
    report += [
        "",
        " ".join(results)
        + " Wskaźnik pomija losowe opóźnienie istniejące przed incydentem i minimalny czas obrotu.",
        "",
        "## Ograniczenia",
        "",
        "Wynik dotyczy sześciu lokalizacji i uwzględnionych dób obsługi. Heurystyka obiegów i DES współdzielą strukturę planu, więc ich zgodność nie potwierdza przewidywania rzeczywistych incydentów. Wskaźnik nie uwzględnia minimum obrotu ani losowych składników modelu. Nie zmieniamy jego wzoru, progów ani lokalizacji po obejrzeniu wyników.",
        "",
        "[Wartości wskaźników i efekty](../benchmarks/final-v1/rankings-cases.csv), [korelacje dobowe](../benchmarks/final-v1/rankings-daily.csv). Brak statystycznego dowodu uniwersalnej przewagi jednego rankingu; wyniki opisują te rozkłady, dawki i lokalizacje.",
        "",
    ]
    path = ROOT / "docs/results/FINAL_RANKINGI_PODATNOSCI.md"
    path.write_text("\n".join(report))
    proof = {
        "producer_sha256": sha256(Path(__file__)),
        "plan_snapshot_sha256": sha256(plan / "snapshot.json"),
        "effect_snapshot_sha256": sha256(source / "partitions/summary/snapshot.json"),
        "formula_commit": "bdc80c3d",
        "formula_sha256": sha256(frozen_formula),
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "rankings-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    run(parser.parse_args().root.resolve())
