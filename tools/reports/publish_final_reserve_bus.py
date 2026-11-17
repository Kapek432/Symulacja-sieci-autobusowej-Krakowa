"""Publikuje porównanie reguł rezerwy z końcowego modelu, po sprawdzeniu pełnej siatki."""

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

LABELS = {
    "control": "Bez rezerwy",
    "delay": "Największe opóźnienie",
    "gap": "Najdłuższa przerwa",
}


def publish(source):
    """Zachowuje parowanie doby/seeda i rozdziela decyzję od oceny przyszłej oferty."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    days, seeds = contract["days"], contract["seeds"]
    for day in days:
        for seed in seeds:
            if not completed_partition(source, f"{day}-s{seed}"):
                raise ValueError(f"brak partycji {day}/{seed}")
    if not completed_partition(source, "summary"):
        raise ValueError("brak podsumowania")
    pairs = pd.read_parquet(source / "partitions/summary/pairs.parquet")
    expected = pd.MultiIndex.from_product(
        [days, seeds, contract["reaction_minutes"], contract["policies"]],
        names=["day", "seed", "reaction_min", "policy"],
    )
    keys = pd.MultiIndex.from_frame(pairs[expected.names])
    if keys.has_duplicates or not keys.sort_values().equals(expected.sort_values()):
        raise ValueError("niekompletna siatka wariantów")
    metrics = [
        "worst_gap_s",
        "mean_wait_s",
        "extra_departures",
        "nominal_service_s",
        "split_actual_gap",
    ]
    if not np.isfinite(pairs[metrics].to_numpy(float)).all():
        raise ValueError("nieokreślona ocena oferty")
    control = pairs.loc[
        pairs.policy.eq("control"),
        ["day", "seed", "reaction_min", "worst_gap_s", "mean_wait_s"],
    ].rename(columns={"worst_gap_s": "control_gap_s", "mean_wait_s": "control_wait_s"})
    pairs = pairs.merge(
        control, on=["day", "seed", "reaction_min"], validate="many_to_one"
    )
    pairs["gap_change_s"] = pairs.worst_gap_s - pairs.control_gap_s
    pairs["wait_change_s"] = pairs.mean_wait_s - pairs.control_wait_s
    if (pairs[["gap_change_s", "wait_change_s"]] > 1e-6).any().any():
        raise ValueError("dodany odjazd nie może pogorszyć tych miar oferty")
    columns = metrics + ["gap_change_s", "wait_change_s"]
    daily = pairs.groupby(["day", "reaction_min", "policy"], as_index=False)[
        columns
    ].mean()
    overall = daily.groupby(["reaction_min", "policy"], as_index=False)[columns].mean()
    # Losujemy całe doby z zachowaniem parowania. N=5 nie daje oceny sezonowej.
    draws = np.random.default_rng(69002).integers(0, len(days), (5000, len(days)))
    intervals = []
    for (reaction, policy), group in daily.groupby(["reaction_min", "policy"]):
        row = {"reaction_min": reaction, "policy": policy}
        for metric in ("wait_change_s", "gap_change_s"):
            values = group.set_index("day").reindex(days)[metric].to_numpy()
            low, high = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
            row.update({metric + "_low": low, metric + "_high": high})
        intervals.append(row)
    overall = overall.merge(
        pd.DataFrame(intervals), on=["reaction_min", "policy"], validate="one_to_one"
    )
    choices = pairs.pivot(
        index=["day", "seed", "reaction_min"], columns="policy", values="route"
    ).fillna("")
    different = choices.delay.ne(choices.gap).groupby("reaction_min").sum()
    table = ROOT / "docs/benchmarks/final-v1"
    table.mkdir(parents=True, exist_ok=True)
    daily.to_csv(table / "reserve-bus-daily.csv", index=False)
    overall.to_csv(table / "reserve-bus-summary.csv", index=False)
    decisions = (
        pairs.groupby(["reaction_min", "policy", "route"], dropna=False)
        .size()
        .rename("n_decisions")
        .reset_index()
    )
    decisions.to_csv(table / "reserve-bus-choices.csv", index=False)
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    for ax, metric, label in zip(
        axes,
        ["wait_change_s", "gap_change_s"],
        [
            "Zmiana średniego czasu do odjazdu [s]",
            "Zmiana największej części przerwy [s]",
        ],
        strict=True,
    ):
        for policy, color in [("delay", "#bc642a"), ("gap", "#126e82")]:
            rows = overall.loc[overall.policy.eq(policy)].sort_values("reaction_min")
            ax.plot(
                rows.reaction_min, rows[metric], "o-", color=color, label=LABELS[policy]
            )
            ax.fill_between(
                rows.reaction_min,
                rows[metric + "_low"],
                rows[metric + "_high"],
                color=color,
                alpha=0.15,
            )
        ax.axhline(0, color="black", lw=0.8)
        ax.set(
            xlabel="Czas reakcji po decyzji o 17:00 [min]",
            ylabel=label,
            xticks=[2, 5, 10],
        )
        ax.grid(alpha=0.25)
    axes[0].legend(fontsize=8)
    fig.suptitle("Autobus rezerwowy: zmiana względem kontroli bez rezerwy")
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/reserve-bus.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)

    def f(value):
        return f"{value:.1f}".replace(".", ",")

    report = [
        "# Końcowe porównanie reguł autobusu rezerwowego",
        "",
        "Sprawdziliśmy, na którą linię wysłać jeden dostępny autobus rezerwowy z Os. Podwawelskiego po zakłóceniu Muzeum Narodowe -> Jubilat. Incydent dodaje pięć minut jazdy przy planowych odjazdach z odcinka między 16:30 a 17:00. O 17:00 podejmujemy decyzję dla jednej z trzech ofert odjeżdżających ze słupka Os. Podwawelskie 01: linii 124 do TAURON Areny Kraków Al. Pokoju 03, linii 300 do Kraków Airport 01 albo linii 708 do Bronowic Małych 08.",
        "",
        "Reguła opóźnienia wybiera linię z największym prognozowanym opóźnieniem następnego odjazdu. Reguła przerwy wybiera najdłuższy prognozowany odstęp między poprzednim a następnym odjazdem. Prognoza korzysta z rozkładu i wykonanych do 17:00 zdarzeń. Pozostałą jazdę poprzednika szacuje według planu. Nie zna przyszłych opóźnień. Przy remisie wybieramy niższy numer linii.",
        "",
        "Rezerwa odjeżdża po 2, 5 lub 10 minutach od decyzji. Linia kwalifikuje się, jeśli przewidywany odjazd rezerwy dzieli prognozowaną przerwę, pozostawiając co najmniej 60 s od obu sąsiednich odjazdów. Gdy nie ma takiej oferty, autobus pozostaje na miejscu. Każdą regułę oceniamy osobno: obie dysponują tym samym pojedynczym zasobem.",
        "",
        "Oceniliśmy "
        + ", ".join(days)
        + f", po {len(seeds)} sparowanych powtórzeń. Daje to {len(days) * len(seeds)} symulacji incydentu i {len(pairs)} ocen oferty z uwzględnieniem kontroli oraz czasów reakcji. Model i parametry wybrano przed TEST. Wyników nie użyto do ich ponownego dopasowania.",
        "",
        "## Co mierzymy",
        "",
        "Średni czas do odjazdu to oczekiwanie osoby przychodzącej równomiernie między 17:00 a 18:00 i wybierającej konkretną linię. Najpierw liczymy je dla każdej z trzech ofert, następnie nadajemy liniom równe wagi. Nie używamy liczby pasażerów ani rozkładu popytu.",
        "",
        "Druga miara dotyczy przerwy między regularnymi odjazdami otaczającymi 17:00. Jeśli rezerwa ją dzieli, bierzemy większą z dwóch części; następnie maksimum spośród trzech linii. Ocenę wykonujemy na przyszłych odjazdach już po podjęciu decyzji. Nie jest to najdłuższa przerwa w całej dobie ani w całej sieci.",
        "",
        "![Wpływ reguły i czasu reakcji na ofertę trzech linii](../figures/final-v1/reserve-bus.png)",
        "",
        "Wartości ujemne oznaczają poprawę względem kontroli z incydentem, bez rezerwy. Pas pokazuje 95% przedział bootstrapowy z losowania całych pięciu dób, przy zachowaniu parowania reguł. Wynik ma zakres tych dwóch dni roboczych i trzech weekendowych.",
        "",
        "| Reakcja [min] | Reguła | Czas do odjazdu [s] | Zmiana czasu do odjazdu [s] | Zmiana największej części przerwy [s] | Wysłanie rezerwy [%] |",
        "| ---: | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in overall.sort_values(["reaction_min", "policy"]).itertuples():
        report.append(
            f"| {row.reaction_min} | {LABELS[row.policy]} | {f(row.mean_wait_s)} | {f(row.wait_change_s)} | {f(row.gap_change_s)} | {f(row.extra_departures * 100)} |"
        )
    gap2 = overall.loc[overall.reaction_min.eq(2) & overall.policy.eq("gap")].iloc[0]
    gap5 = overall.loc[overall.reaction_min.eq(5) & overall.policy.eq("gap")].iloc[0]
    report += [
        "",
        "## Co wynika z porównania",
        "",
        f"W badanej próbie obie reguły dają bardzo zbliżone wyniki. Przy reakcji 2 min wybór według najdłuższej przerwy zmniejsza średni czas do odjazdu o {f(-gap2.wait_change_s)} s, a największą część przerwy o {f(-gap2.gap_change_s)} s. Przy reakcji 5 min średni czas do odjazdu zmniejsza się o {f(-gap5.wait_change_s)} s, lecz skrócenie największej części przerwy jest mniejsze. To różne cele: najlepszy moment dodatkowego odjazdu zależy także od wybranej miary, nie tylko od szybkości reakcji. Mały wpływ na średnią uwzględnia wszystkie trzy linie i całą godzinę, podczas gdy autobus dodajemy tylko raz do jednej oferty.",
        "",
        "## Różnice decyzji",
        "",
        "Liczba przypadków, w których reguły wybrały inną linię lub jedna z nich pozostawiła autobus na miejscu:",
        "",
    ]
    for reaction, count in different.items():
        report.append(
            f"- Reakcja {reaction} min: {count} z {len(days) * len(seeds)} par doba/seed."
        )
    report += [
        "",
        "## Założenia i koszt",
        "",
        "Przyjęliśmy, że autobus i kierowca są dostępni na Os. Podwawelskim o 17:00. Interwencja dodaje jeden odjazd wybranej oferty, bez usuwania regularnego kursu i bez zmiany jego trajektorii. Ocena dotyczy oferty na tym terminalu. Nie symulujemy przejazdu nowego pojazdu przez całą trasę, dalszego przydziału ani powrotu rezerwy; nie wyznaczamy więc całkowitego kosztu dyżuru. Tabela źródłowa zawiera planowy czas jednokierunkowego kursu jako pomocniczą miarę zakresu usługi.",
        "",
        "Wynik nie potwierdza skuteczności w całym mieście. Nie uwzględnia zapełnienia pojazdów, popytu, reakcji dyspozytora ani wpływu nowego autobusu na ruch. [Wyniki dobowe](../benchmarks/final-v1/reserve-bus-daily.csv), [pełne podsumowanie i przedziały](../benchmarks/final-v1/reserve-bus-summary.csv), [wybrane linie i brak wysłania](../benchmarks/final-v1/reserve-bus-choices.csv).",
        "",
    ]
    path = ROOT / "docs/results/FINAL_AUTOBUS_REZERWOWY.md"
    path.write_text("\n".join(report))
    proof = {
        "source": str(source.relative_to(ROOT)),
        "run_sha256": sha256(source / "run.json"),
        "summary_sha256": sha256(source / "partitions/summary/snapshot.json"),
        "producer_sha256": sha256(Path(__file__)),
        "evaluations": len(pairs),
        "days": days,
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "reserve-bus-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/scenario-reserve-bus",
    )
    publish(parser.parse_args().source.resolve())
