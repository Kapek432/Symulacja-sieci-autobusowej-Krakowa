"""Publikuje końcowe sparowane zakłócenia z zachowaniem poziomu doby."""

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
    """Sprawdza komplet 5x30x18 wyników i publikuje tabelę oraz wykres."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    days, seeds = contract["days"], contract["seeds"]
    expected = pd.MultiIndex.from_product(
        [
            days,
            seeds,
            [loc["id"] for loc in contract["locations"]],
            contract["doses_s"],
        ],
        names=["day", "seed", "id", "dose_s"],
    )
    for day in days:
        for seed in seeds:
            if not completed_partition(source, f"{day}-s{seed}"):
                raise ValueError(f"brak wyników {day}/{seed}")
    if not completed_partition(source, "summary"):
        raise ValueError("brak podsumowania")
    pairs = pd.read_parquet(source / "partitions/summary/pairs.parquet")
    keys = pd.MultiIndex.from_frame(pairs[expected.names])
    if (
        keys.has_duplicates
        or len(keys) != len(expected)
        or not keys.sort_values().equals(expected.sort_values())
    ):
        raise ValueError("niekompletna siatka scenariuszy")
    columns = [
        "exposed_trips",
        "direct_trips",
        "downstream_trips",
        "affected_routes",
        "downstream_routes",
        "terminal_extra_s",
        "last_impact_after_end_s",
        "affected_block_ends",
        "impact_after_midnight",
    ]
    if not np.isfinite(pairs[columns].to_numpy(float)).all():
        raise ValueError("nieokreślone wyniki")
    daily = pairs.groupby(["day", "id", "dose_s"], as_index=False)[columns].mean()
    overall = daily.groupby(["id", "dose_s"], as_index=False)[columns].mean()
    # Losujemy całe doby, zachowując wylosowany zestaw dla wszystkich lokalizacji.
    # To nie jest przedział sezonowy: próba obejmuje tylko pięć ustalonych dób.
    draw = np.random.default_rng(69001).integers(0, len(days), (5000, len(days)))
    intervals = []
    for (location, dose), group in daily.groupby(["id", "dose_s"]):
        values = group.set_index("day").reindex(days).downstream_trips.to_numpy()
        low, high = np.quantile(values[draw].mean(axis=1), [0.025, 0.975])
        intervals.append(
            {
                "id": location,
                "dose_s": dose,
                "day_bootstrap_low": low,
                "day_bootstrap_high": high,
            }
        )
    overall = overall.merge(
        pd.DataFrame(intervals), on=["id", "dose_s"], validate="one_to_one"
    )
    names = {
        loc["id"]: loc["from_name"] + " -> " + loc["to_name"]
        for loc in contract["locations"]
    }
    overall["location"] = overall.id.map(names)
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out / "disruptions-daily.csv", index=False)
    overall.to_csv(out / "disruptions-summary.csv", index=False)
    fig, axes = plt.subplots(2, 3, figsize=(13, 7), sharex=True, sharey=True)
    for ax, (location, name) in zip(axes.flat, names.items(), strict=True):
        group = overall.loc[overall.id.eq(location)].sort_values("dose_s")
        for day in days:
            values = daily.loc[daily.id.eq(location) & daily.day.eq(day)].sort_values(
                "dose_s"
            )
            ax.plot(
                values.dose_s / 60,
                values.downstream_trips,
                color="#777777",
                alpha=0.35,
                lw=1,
            )
        ax.plot(
            group.dose_s / 60,
            group.downstream_trips,
            "o-",
            color="#126e82",
            lw=2,
            label="Średnia z pięciu dób",
        )
        ax.fill_between(
            group.dose_s / 60,
            group.day_bootstrap_low,
            group.day_bootstrap_high,
            color="#126e82",
            alpha=0.15,
            label="95% bootstrap dób",
        )
        ax.set_title(name.replace(" -> ", " ->\n"), fontsize=10)
        ax.set_xticks([2, 5, 10])
        ax.grid(alpha=0.25)
    axes[0, 0].legend(fontsize=8)
    fig.supxlabel("Dodatkowy czas jazdy na wybranym odcinku [min]")
    fig.supylabel("Kolejne kursy z dodatkowym opóźnieniem >= 60 s [kursy]")
    fig.suptitle("Rozchodzenie się zakłócenia w obiegach pojazdów")
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/disruptions-dose.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)
    five = overall.loc[overall.dose_s.eq(300)].sort_values(
        "downstream_trips", ascending=False
    )

    def f(value):
        return f"{value:.1f}".replace(".", ",")

    report = [
        "# Końcowe zakłócenia w sześciu lokalizacjach",
        "",
        "Sprawdziliśmy, jak pojedyncze spowolnienie może opóźnić kolejne kursy tego samego pojazdu. Każdą lokalizację badaliśmy osobno: dodaliśmy 2, 5 albo 10 minut jazdy na jednym skierowanym odcinku. Zakłócenie obejmowało tylko przejazdy z rozkładowym odjazdem w oknie 16:30-17:00. Nie zmienialiśmy godzin odjazdów ani obiegów w planie.",
        "",
        "Użyliśmy pełnego DES wybranego na SELECT, z oczekiwaniem na rozkładowy odjazd na początku każdego kursu. Dla każdej doby i każdego seeda kontrola oraz wszystkie interwencje korzystały z tych samych losowań. Kurs uznajemy za dotknięty, gdy na co najmniej jednym przystanku przyjeżdża o minimum 60 s później niż w kontroli. Kursy bezpośrednie przejeżdżają badany odcinek w oknie; kolejne kursy przejmują skutki przez obieg pojazdu.",
        "",
        "Dobami oceny są "
        + ", ".join(days)
        + f". Na każdą dobę przypada {len(seeds)} sparowanych powtórzeń i 18 interwencji. Łącznie otrzymaliśmy {len(pairs)} porównań interwencji z kontrolą. Podane średnie najpierw uśredniają powtórzenia w dobie, a potem doby z równymi wagami.",
        "",
        "![Liczba kolejnych opóźnionych kursów w zależności od dawki zakłócenia](../figures/final-v1/disruptions-dose.png)",
        "",
        "Szare linie pokazują średnie dla poszczególnych dób. Pas pokazuje 95% przedział bootstrapowy uzyskany przez losowanie całych dób, z zachowaniem parowania lokalizacji. Obejmuje zmienność w tych pięciu dobach; przy dwóch dniach roboczych i trzech weekendowych nie opisuje stabilności sezonowej ani reprezentatywnego tygodnia.",
        "",
        "## Zakłócenie o pięć minut",
        "",
        "Tabela rozdziela kursy, które przejeżdżają utrudniony odcinek, od dalszych kursów tego samego pojazdu. Liczby są średnimi z powtórzeń i dób, dlatego mogą być ułamkowe. Ostatnia kolumna sumuje dodatkowe spóźnienie na końcach wszystkich kursów, a następnie przelicza sekundy na minuty; nie jest czasem oczekiwania pasażerów.",
        "",
        "| Odcinek | Kursy eksponowane | Kursy bezpośrednio opóźnione | Kolejne opóźnione kursy | Suma na końcach kursów [min] |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for row in five.itertuples():
        report.append(
            f"| {row.location} | {f(row.exposed_trips)} | {f(row.direct_trips)} | {f(row.downstream_trips)} | {f(row.terminal_extra_s / 60)} |"
        )
    ten = (
        overall.loc[overall.dose_s.eq(600)]
        .sort_values("downstream_trips", ascending=False)
        .iloc[0]
    )
    p2 = five.loc[five.id.eq("P2")].iloc[0]
    p3 = five.loc[five.id.eq("P3")].iloc[0]
    report += [
        "",
        "## Co wynika z porównania",
        "",
        f"Przy dawce pięciu minut najwięcej kolejnych kursów opóźnia odcinek {five.iloc[0].location}: średnio {f(five.iloc[0].downstream_trips)} kursu. Plac Inwalidów -> AGH / UR oraz Rondo Grunwaldzkie -> Konopnickiej mają tę samą średnią liczbę kursów bezpośrednio opóźnionych ({f(p2.direct_trips)}), ale skutek przechodzi odpowiednio na {f(p2.downstream_trips)} i {f(p3.downstream_trips)} kolejnego kursu. Sama liczba przejazdów odcinka nie wyjaśnia całego zasięgu skutków; znaczenie mają też dalsze obiegi i dostępne przerwy.",
        "",
        f"Dla dawki dziesięciu minut najwyższą średnią uzyskał odcinek {ten.location}: {f(ten.downstream_trips)} kolejnego kursu. Kolejność lokalizacji zależy więc także od wielkości zakłócenia. To porównanie średnich z pięciu dób; nakładające się przedziały nie pozwalają traktować każdej różnicy jako jednoznacznej przewagi.",
        "",
        "## Zakres wniosków",
        "",
        "To eksperyment w zamrożonym modelu. Wyniki zależą od rozkładu, przerw między kursami i parametrów przekazywania opóźnienia. Nie uwzględniają reakcji dyspozytora, objazdów ani przenoszenia korka na inne odcinki. Lokalizacje zachowano z wcześniejszego protokołu; nie wybrano ich na podstawie końcowego rankingu skutków. Próg dotyczy dodatkowego opóźnienia względem kontroli, a nie opóźnienia względem rozkładu.",
        "",
        "[Pełna tabela wszystkich dawek](../benchmarks/final-v1/disruptions-summary.csv), [wyniki dobowe](../benchmarks/final-v1/disruptions-daily.csv). Pliki zawierają także zasięg linii, czas ostatniego przekroczenia progu od 17:00 oraz liczbę obiegów kończących dobę z utrzymującym się skutkiem. W takim obiegu dalszy czas zaniku nie jest znany.",
        "",
    ]
    path = ROOT / "docs/results/FINAL_ZAKLOCENIA.md"
    path.write_text("\n".join(report))
    proof = {
        "source": str(source.relative_to(ROOT)),
        "run_sha256": sha256(source / "run.json"),
        "summary_sha256": sha256(source / "partitions/summary/snapshot.json"),
        "producer_sha256": sha256(Path(__file__)),
        "pairs": len(pairs),
        "days": days,
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (out / "disruptions-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/scenario-disruptions",
    )
    publish(parser.parse_args().source.resolve())
