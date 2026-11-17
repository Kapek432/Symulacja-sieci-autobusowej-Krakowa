"""Publikuje końcowe wyniki zmiany rozkładu i przerw linii 301."""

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


def publish(source):
    """Weryfikuje pełną siatkę powtórzeń przed publikacją wyników."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    for day in contract["days"]:
        for seed in contract["seeds"]:
            if not completed_partition(source, f"{day}-s{seed}"):
                raise ValueError(f"brak partycji {day}/{seed}")
    if not completed_partition(source, "summary"):
        raise ValueError("brak podsumowania")
    pairs = pd.read_parquet(source / "partitions/summary/pairs.parquet")
    expected = pd.MultiIndex.from_product(
        [contract["days"], contract["seeds"], contract["buffers_min"]],
        names=["day", "seed", "buffer_min"],
    )
    keys = pd.MultiIndex.from_frame(pairs[expected.names])
    if keys.has_duplicates or not keys.sort_values().equals(expected.sort_values()):
        raise ValueError("niekompletna siatka wariantów")
    if not np.isfinite(pairs.select_dtypes("number").to_numpy()).all():
        raise ValueError("nieokreślone wyniki")
    daily = (
        pairs.groupby(["day", "buffer_min"], as_index=False)
        .mean(numeric_only=True)
        .drop(columns="seed")
    )
    overall = daily.groupby("buffer_min", as_index=False).mean(numeric_only=True)
    tables = ROOT / "docs/benchmarks/final-v1"
    tables.mkdir(parents=True, exist_ok=True)
    daily.to_csv(tables / "buffer-301-daily.csv", index=False)
    overall.to_csv(tables / "buffer-301-summary.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.3))
    specs = [
        ("mean_late_change_s", "Zmiana spóźnienia względem własnego planu [s]"),
        ("actual_arrival_change_s", "Rzeczywista zmiana godziny przyjazdu [s]"),
    ]
    for ax, (column, label) in zip(axes, specs, strict=True):
        for day in contract["days"]:
            rows = daily.loc[daily.day.eq(day)].sort_values("buffer_min")
            ax.plot(rows.buffer_min, rows[column], color="#888888", alpha=0.4, lw=1)
        ax.plot(
            overall.buffer_min,
            overall[column],
            "o-",
            color="#126e82",
            label="Średnia z pięciu dób",
        )
        ax.axhline(0, color="black", lw=0.7)
        ax.set(
            xlabel="Dodana przerwa przed kwalifikującym się kursem [min]",
            ylabel=label,
            xticks=[0, 2, 5, 8],
        )
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=8)
    fig.suptitle("Linia 301: punktualność i rzeczywista godzina przyjazdu")
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/buffer-301.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)

    def f(number):
        return f"{number:.1f}".replace(".", ",")

    report = [
        "# Końcowy eksperyment z przerwami linii 301",
        "",
        "Sprawdziliśmy, co zmieni wydłużenie przerw między kursami linii 301. W wariantach +2, +5 i +8 minut przesunęliśmy w rozkładzie początek kursu z planowym startem między 15:00 a 19:00, jeśli ma poprzednika w tym samym obiegu. Tak samo przesunęliśmy wszystkie późniejsze kursy pojazdu. Kolejna kwalifikująca się przerwa dodaje następne przesunięcie. Nie skracaliśmy czasu jazdy.",
        "",
        "Symulację wykonaliśmy na pełnym modelu DES wybranym przed TEST. Kontrola i trzy zmienione plany używają tych samych losowań pełnej sieci. Przesunięty odjazd może trafić na inne okno wspólnych zakłóceń. Nie dopasowywaliśmy parametrów do efektów eksperymentu. Kontrola techniczna sprawdza, czy obiegi niezwiązane z 301 zachowują trajektorie.",
        "",
        "Ocena obejmuje "
        + ", ".join(contract["days"])
        + f", po {len(contract['seeds'])} sparowanych powtórzeń. Wszystkie miary przyjazdu dotyczą kursów 301 w całej dobie, z pominięciem pierwszego przystanku każdego kursu. Najpierw uśredniamy powtórzenia w dobie, następnie doby z równymi wagami.",
        "",
        "![Zmiana punktualności i rzeczywistych godzin przyjazdu](../figures/final-v1/buffer-301.png)",
        "",
        "Na lewym wykresie wartość ujemna oznacza mniejsze spóźnienie względem własnego, zmienionego planu. Na prawym wartość dodatnia oznacza późniejszy rzeczywisty przyjazd niż w kontroli. Szare linie pokazują poszczególne doby. Te miary odpowiadają na różne pytania: bardziej punktualny autobus nie musi dojeżdżać wcześniej.",
        "",
        "| Dodana przerwa [min] | Średnie spóźnienie względem własnego planu [s] | Zmiana spóźnienia [s] | Faktyczna zmiana godziny przyjazdu [s] | Dodatkowa zajętość pojazdów [h/dobę] |",
        "| ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in overall.itertuples():
        report.append(
            f"| {row.buffer_min} | {f(row.mean_late_s)} | {f(row.mean_late_change_s)} | {f(row.actual_arrival_change_s)} | {f(row.extra_occupied_hours)} |"
        )
    five = overall.loc[overall.buffer_min.eq(5)].iloc[0]
    report += [
        "",
        f"Wariant +5 min zmienił średnie spóźnienie względem własnego planu o {f(five.mean_late_change_s)} s, a faktyczny przyjazd przesunął średnio o {f(five.actual_arrival_change_s)} s. Dodatkowa zajętość wyniosła {f(five.extra_occupied_hours)} h na dobę. W uzyskanych średnich dodanie przerw nie poprawiło punktualności. Różnica spóźnienia jest mała w porównaniu ze zmianą godzin przyjazdu; wynik nie uzasadnia przesuwania całego planu jako sposobu przyspieszenia podróży.",
        "",
        "Zajętość oznacza czas od pierwszego odjazdu do ostatniego przyjazdu w obiegu, łącznie z przerwami. Jej przyrost opisuje koszt przesuniętego planu w modelu; nie wyznacza liczby dodatkowych autobusów potrzebnych do zachowania pierwotnych godzin odjazdu.",
        "",
        "Wyniki dotyczą pięciu ustalonych dób: dwóch roboczych i trzech weekendowych. Nie obejmują zachowania pasażerów, reakcji dyspozytora ani zmiany popytu po przesunięciu rozkładu. [Wyniki dobowe](../benchmarks/final-v1/buffer-301-daily.csv) i [pełne podsumowanie](../benchmarks/final-v1/buffer-301-summary.csv).",
        "",
    ]
    path = ROOT / "docs/results/FINAL_PRZERWY_301.md"
    path.write_text("\n".join(report))
    proof = {
        "source": str(source.relative_to(ROOT)),
        "run_sha256": sha256(source / "run.json"),
        "summary_sha256": sha256(source / "partitions/summary/snapshot.json"),
        "producer_sha256": sha256(Path(__file__)),
        "pairs": len(pairs),
        "days": contract["days"],
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (tables / "buffer-301-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/scenario-buffer-301",
    )
    publish(parser.parse_args().source.resolve())
