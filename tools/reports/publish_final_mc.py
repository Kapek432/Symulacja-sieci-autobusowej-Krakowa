"""Publikuje stabilność Monte Carlo i skrajne losowania bez obcinania wyników."""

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
    """Sprawdza 3090 przebiegów i porównuje 30/100/300 losowań z referencją 1000."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    for day in contract["days"]:
        if not completed_partition(source, day + "-stability"):
            raise ValueError("brak stabilności dnia " + day)
    tails, stability, observations, coverage, manifests = [], [], [], [], {}
    for day in contract["days"]:
        for key in (day + "-inputs", day + "-stability"):
            if not completed_partition(source, key):
                raise ValueError("brak partycji " + key)
            manifests[key] = sha256(source / "partitions" / key / "snapshot.json")
        stability.append(
            pd.read_parquet(
                source / "partitions" / (day + "-stability") / "stability.parquet"
            )
        )
        observations.append(
            pd.read_parquet(
                source / "partitions" / (day + "-inputs") / "observed.parquet"
            ).assign(day=day)
        )
        coverage.append(
            pd.read_parquet(
                source / "partitions" / (day + "-inputs") / "coverage.parquet"
            ).assign(day=day)
        )
        for stage, seeds in [
            ("original", contract["original_seeds"]),
            ("extra", contract["additional_seeds"]),
        ]:
            for batch in range(0, len(seeds), 10):
                key = f"{day}-{stage}-{batch // 10:03d}"
                if not completed_partition(source, key):
                    raise ValueError("brak checkpointu " + key)
                manifests[key] = sha256(source / "partitions" / key / "snapshot.json")
                frame = pd.read_parquet(source / "partitions" / key / "tails.parquet")
                expected = pd.MultiIndex.from_product(
                    [seeds[batch : batch + 10], contract["routes"]],
                    names=["seed", "route_id"],
                )
                actual = pd.MultiIndex.from_frame(frame[expected.names])
                if actual.has_duplicates or not actual.sort_values().equals(
                    expected.sort_values()
                ):
                    raise ValueError("niepełna siatka losowań")
                tails.append(frame)
    tails = pd.concat(tails, ignore_index=True)
    stability = pd.concat(stability, ignore_index=True)
    extra = tails.loc[tails.stage.eq("extra")]
    aggregate = extra.groupby(["day", "route_id"], as_index=False).agg(
        simulated_segments=("n_segments", "sum"),
        eta_gt_1h=("eta_gt_1h", "sum"),
        eta_lt_minus1h=("eta_lt_minus1h", "sum"),
        max_eta_s=("max_eta_s", "max"),
        travel_gt_1h=("travel_gt_1h", "sum"),
        max_travel_s=("max_travel_s", "max"),
        minimum_travel_hits=("minimum_travel_hits", "sum"),
        simulated_arrivals=("n_arrivals", "sum"),
        arrival_gt_1h=("arrival_gt_1h", "sum"),
        max_arrival_delay_s=("max_arrival_delay_s", "max"),
        mean_run_p90_abs_delay_s=("p90_abs_delay_s", "mean"),
    )
    aggregate["eta_gt_1h_per_million"] = (
        1e6 * aggregate.eta_gt_1h / aggregate.simulated_segments.replace(0, np.nan)
    )
    aggregate["arrival_gt_1h_pct"] = (
        100 * aggregate.arrival_gt_1h / aggregate.simulated_arrivals.replace(0, np.nan)
    )
    aggregate["minimum_travel_pct"] = (
        100
        * aggregate.minimum_travel_hits
        / aggregate.simulated_segments.replace(0, np.nan)
    )
    obs = pd.concat(observations, ignore_index=True)
    observed = []
    for (day, route), frame in obs.groupby(["day", "route_id"]):
        values = frame.arr_delay_s.to_numpy(float)
        observed.append(
            {
                "day": day,
                "route_id": route,
                "n_gps": len(values),
                "gps_p90_abs_delay_s": float(np.quantile(np.abs(values), 0.9)),
                "gps_arrival_gt_1h_pct": float(100 * (values > 3600).mean()),
                "gps_max_arrival_delay_s": float(values.max()),
            }
        )
    observed = pd.DataFrame(observed)
    aggregate = aggregate.merge(
        observed, on=["day", "route_id"], how="left", validate="one_to_one"
    )
    weighted = stability.assign(error_sum=stability.n_arrivals * stability.mc_mae_s)
    daily = weighted.groupby(["day", "estimate", "replications"], as_index=False)[
        ["error_sum", "n_arrivals"]
    ].sum()
    daily["mc_mae_s"] = daily.error_sum / daily.n_arrivals
    table = ROOT / "docs/benchmarks/final-v1"
    table.mkdir(parents=True, exist_ok=True)
    stability.to_csv(table / "mc-stability-line.csv", index=False)
    daily.to_csv(table / "mc-stability-daily.csv", index=False)
    aggregate.to_csv(table / "mc-tails.csv", index=False)
    pd.concat(coverage, ignore_index=True).to_csv(
        table / "mc-coverage.csv", index=False
    )
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    for day, group in daily.groupby("day"):
        part = group.loc[group.estimate.str.startswith("extra")].sort_values(
            "replications"
        )
        (line,) = axes[0].plot(part.replications, part.mc_mae_s, "o-", label=day)
        original = group.loc[group.estimate.eq("original30")].iloc[0]
        axes[0].scatter(
            [30], [original.mc_mae_s], marker="x", color=line.get_color(), s=70
        )
    axes[0].set(
        xlabel="Liczba dodatkowych replikacji",
        ylabel="Średnia różnica od referencji 1000 [s]",
        xscale="log",
        xticks=[30, 100, 300, 1000],
        xticklabels=["30", "100", "300", "1000"],
        title="Stabilność średniej prognozy",
    )
    axes[0].legend(fontsize=8)
    maximum = aggregate.groupby("route_id").max_eta_s.max().sort_index()
    axes[1].bar(maximum.index, maximum, color="#126e82")
    axes[1].axhline(3600, color="#bc642a", linestyle="--", label="1 godzina")
    axes[1].set(
        xlabel="Linia",
        ylabel="Największe dodatkowe eta [s]",
        title="Największy szum odcinka w 1000 losowaniach",
    )
    axes[1].tick_params(axis="x", labelrotation=45)
    axes[1].legend(fontsize=8)
    for ax in axes:
        ax.grid(alpha=0.2)
        ax.set_axisbelow(True)
    fig.tight_layout()
    figure = ROOT / "docs/figures/final-v1/mc-stability-tails.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)

    def f(value):
        return f"{value:.1f}".replace(".", ",")

    report = [
        "# Stabilność losowań i skrajne opóźnienia",
        "",
        "Sprawdziliśmy niezmieniony końcowy model na "
        + ", ".join(contract["days"])
        + ". Są to pierwsze poniedziałek, sobota i niedziela w CALIB. Linie to "
        + ", ".join(contract["routes"])
        + ": sześć wcześniej ustalonych linii korytarza, 195, 301, nocna 610 i linia z największą liczbą obserwacji CALIB wśród fallbacków z co najmniej trzema dniami danych. Dobór nie korzysta z wyników TEST.",
        "",
        "Na każdej dobie wykonaliśmy 30 oryginalnych oraz 1000 dodatkowych replikacji z seedami 71001-72000, łącznie 3090 przebiegów. Symulowane są pełne obiegi wybranych linii. Projekcja zachowuje losowania pełnej sieci; dla pierwszego oryginalnego i dodatkowego seeda każdej doby sprawdzono zgodność z pełnosieciową symulacją do 0,000001 s. Początki obiegów korzystają z rozkładu losowego modelu, bez GPS ocenianego dnia.",
        "",
        "## Stabilność średniej prognozy",
        "",
        "Referencją jest średnia z 1000 dodatkowych replikacji. Dla tych samych przyjazdów mierzymy średnią bezwzględną różnicę między średnią z mniejszej liczby replikacji a tą referencją. Wartości są w sekundach; nie są błędem względem rzeczywistości. Referencja sama ma błąd Monte Carlo. Podzbiory 30/100/300 są zagnieżdżone w 1000, dlatego przy 1000 różnica wynosi zero z definicji. Oryginalne 30 seedów stanowi osobne porównanie.",
        "",
        "![Stabilność prognozy i skrajne szumy](../figures/final-v1/mc-stability-tails.png)",
        "",
        "Na lewym wykresie krzyżyki oznaczają oryginalne 30 seedów. Linie pokazują podzbiory dodatkowych losowań. Każdy przyjazd ma równą wagę w danej dobie; braki wsparcia pozostają w tabeli pokrycia. Miary RMSE względem GPS w tabelach źródłowych dotyczą CALIB i służą diagnostyce, nie niezależnej walidacji.",
        "",
        "| Doba | Oryginalne 30: różnica od 1000 [s] | Dodatkowe 30 [s] | Dodatkowe 100 [s] | Dodatkowe 300 [s] |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for day, group in daily.groupby("day"):
        values = group.set_index("estimate").mc_mae_s
        report.append(
            f"| {day} | {f(values['original30'])} | {f(values['extra30'])} | {f(values['extra100'])} | {f(values['extra300'])} |"
        )
    report += [
        "",
        "## Skrajne losowania i czasy",
        "",
        f"W dodatkowych losowaniach odnotowano {int(extra.eta_gt_1h.sum())} dodatnich szumów eta ponad godzinę oraz {int(extra.eta_lt_minus1h.sum())} poniżej minus godziny. Największe dodatnie eta wyniosło {f(extra.max_eta_s.max())} s. Liczba przejazdów odcinka trwających ponad godzinę wynosi {int(extra.travel_gt_1h.sum())}, a największy czas jazdy odcinka {f(extra.max_travel_s.max())} s. Żadnego przebiegu nie usunięto ani nie obcięto skrajnego szumu.",
        "",
        "Eta oznacza losowy składnik czasu odcinka, a nie całe opóźnienie przyjazdu. Ostateczny czas jazdy ma fizyczne minimum 1 s, więc ujemne przyrosty mogą aktywować to minimum. Dodatni ogon pozostaje nieograniczony. Brak losowania ponad próg w tej próbie nie dowodzi, że model nie może go wygenerować.",
        "",
        "Tabela ogonów rozdziela przekroczenia eta, czasu jazdy i opóźnienia przyjazdu. Zawiera częstość aktywnego minimum oraz porównanie 90. percentyla bezwzględnego opóźnienia na wspólnych przyjazdach GPS. Wartość modelowa jest średnią percentyli poszczególnych przebiegów; nie jest percentylem średniej prognozy.",
        "",
        "## Co wynika z diagnostyki",
        "",
        f"Oryginalne 30 losowań różni się od referencji średnio o {f(daily.loc[daily.estimate.eq('original30'), 'mc_mae_s'].min())}-{f(daily.loc[daily.estimate.eq('original30'), 'mc_mae_s'].max())} s na przyjazd w badanych dobach. Przy 100 dodatkowych losowaniach różnica wynosi {f(daily.loc[daily.estimate.eq('extra100'), 'mc_mae_s'].min())}-{f(daily.loc[daily.estimate.eq('extra100'), 'mc_mae_s'].max())} s, a przy 300 wynosi {f(daily.loc[daily.estimate.eq('extra300'), 'mc_mae_s'].min())}-{f(daily.loc[daily.estimate.eq('extra300'), 'mc_mae_s'].max())} s. Mniejsza różnica dla większego N jest częściowo związana ze wspólnymi losowaniami referencji. Diagnoza dotyczy poziomu średniej prognozy DES; nie jest bezpośrednią oceną niepewności sparowanej różnicy między modelami.",
        "",
        f"Brak ekstremalnych szumów godzinnych nie oznacza odtworzenia wszystkich dużych opóźnień z GPS. Przykładowo dla 301 modelowy średni 90. percentyl bezwzględnego opóźnienia w badanych dobach wynosi {f(aggregate.loc[aggregate.route_id.eq('301'), 'mean_run_p90_abs_delay_s'].min())}-{f(aggregate.loc[aggregate.route_id.eq('301'), 'mean_run_p90_abs_delay_s'].max())} s, a w GPS {f(aggregate.loc[aggregate.route_id.eq('301'), 'gps_p90_abs_delay_s'].min())}-{f(aggregate.loc[aggregate.route_id.eq('301'), 'gps_p90_abs_delay_s'].max())} s. Wyniki dla innych linii są mieszane. Aktywne minimum jazdy i pokrycie GPS trzeba oceniać obok samej stabilności losowań; dla fallbacku 476 na weekend brak ocenialnego GPS, mimo obecności planowych kursów.",
        "",
        "## Zakres wniosków",
        "",
        "Ta próba mierzy zmienność losowań przy stałych parametrach i rozkładach. Nie obejmuje niepewności estymacji parametrów ani reprezentatywności całego miasta i sezonu. Dodatkowe losowania nie zmieniają modelu, jego wyboru ani głównej oceny TEST z 30 seedami. Sprawdzone dni pochodzą z CALIB, a zestaw linii jest celowy.",
        "",
        "[Stabilność według linii](../benchmarks/final-v1/mc-stability-line.csv), [stabilność dobowa](../benchmarks/final-v1/mc-stability-daily.csv), [ogony i GPS](../benchmarks/final-v1/mc-tails.csv), [pokrycie](../benchmarks/final-v1/mc-coverage.csv).",
        "",
    ]
    path = ROOT / "docs/results/FINAL_STABILNOSC_MC.md"
    path.write_text("\n".join(report))
    proof = {
        "producer_sha256": sha256(Path(__file__)),
        "run_sha256": sha256(source / "run.json"),
        "partitions": manifests,
        "runs": 3090,
        "extra_eta_gt_1h": int(extra.eta_gt_1h.sum()),
        "max_extra_eta_s": float(extra.max_eta_s.max()),
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "mc-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source", type=Path, default=ROOT / "data/processed/final-v1/diagnostics-mc"
    )
    publish(parser.parse_args().source.resolve())
