"""Ocenia historyczne heurystyki podatności wobec końcowych efektów DES."""

import argparse
import importlib.util
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.shocks import shock_exposure
from krakbus.validation.artifacts import completed_partition

matplotlib.use("Agg")
from matplotlib import pyplot as plt

old_path = sys.path.copy()
try:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from publish_final_rankings import HELPER, verify_historical_helper

    sys.path.insert(0, str(ROOT / "tools/network_experiments"))
    spec = importlib.util.spec_from_file_location("old_rank_formula", HELPER)
    formula = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(formula)
finally:
    sys.path[:] = old_path


def rank_correlation(predicted, actual):
    """Zwraca Spearmana ze średnimi rangami remisów; stałe rankingi dają NaN."""
    pred = pd.Series(predicted).rank()
    obs = pd.Series(actual).rank()
    if pred.nunique() <= 1 or obs.nunique() <= 1:
        return np.nan
    return float(pred.corr(obs))


def run(root, *, plan_only=False):
    """Najpierw odtwarza predyktory z GTFS, potem porównuje je z efektami DES."""
    source = root / "scenario-disruptions"
    contract = json.loads((source / "run.json").read_text())["identity"]
    historical = subprocess.check_output(
        ["git", "show", "bdc80c3d:tools/m6/disruption_sensitivity.py"], cwd=ROOT
    )
    verify_historical_helper(historical)
    raw = root / "raw-inputs"
    verify_snapshot(raw)
    if sha256(raw / "snapshot.json") != contract["raw"]:
        raise ValueError("inne źródła GTFS")
    import sys

    sys.path.insert(0, str(ROOT / "tools/calibration"))
    from extended_test_inputs import build_network, evaluation_index

    index = evaluation_index(root)
    rows = []
    for day in contract["days"]:
        net = build_network(index, day, "Europe/Warsaw")
        for loc in contract["locations"]:
            for dose in contract["doses_s"]:
                shock = SegmentShock(
                    loc["from_stop"], loc["to_stop"], *contract["window_s"], dose
                )
                exposure = shock_exposure(net, (shock,))
                direct = exposure.trip_id.unique()
                reached = descendants(net.trips, direct)
                counts = exposure.trip_id.value_counts()
                reserve = formula._plan_score(net.trips, direct, counts, dose, reached)
                rows.append(
                    {
                        "day": day,
                        "id": loc["id"],
                        "dose_s": dose,
                        "frequency": len(exposure),
                        "reserve": reserve,
                    }
                )
    predictors = pd.DataFrame(rows)
    with tempfile.TemporaryDirectory() as work:
        archived_formula = Path(work) / "formula.py"
        archived_formula.write_bytes(historical)
        plan = create_snapshot(
            root,
            "diagnostics-rankings-plan",
            {
                "scope": "GTFS_only_fixed_historical_formula",
                "formula_commit": "bdc80c3d",
                "retrospective_recalculation": True,
            },
            {"predictors.parquet": predictors},
            {
                "formula.py": archived_formula,
                "run.json": source / "run.json",
                "raw.json": raw / "snapshot.json",
            },
        )
    if plan_only:
        return plan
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
    report += [
        "",
        "Dla dawek 2 i 5 min wskaźnik przerw i obiegów wskazuje zero dalszych kursów we wszystkich lokalizacjach, więc nie tworzy rankingu. DES nadal pokazuje skutki pośrednie: prosty wskaźnik pomija losowe opóźnienie istniejące przed incydentem i minimum obrotu. Przy 10 min wskaźnik staje się zróżnicowany i ma wyższą średnią korelację niż liczba przejazdów. To wynik tych przypadków, nie uniwersalna przewaga bardziej złożonego wzoru.",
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
        "formula_sha256": sha256(plan / "formula.py"),
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "rankings-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--plan-only", action="store_true")
    args = parser.parse_args()
    run(args.root.resolve(), plan_only=args.plan_only)
