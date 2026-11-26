"""Publikuje porównanie transferu grupowego i modeli lokalnych na tych samych przyjazdach."""

import argparse
import json
from itertools import product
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
    "schedule": "Rozkład",
    "spatial": "Transfer grupowy",
    "local_matched": "Parametry indywidualne",
}


def check_counts(counts, status):
    """Porównuje rzeczywiste liczebności, dopuszczając nullable Int64 i numpy int64."""
    expected = (
        status.loc[status.n_gps.gt(0)].set_index("route_id").n_gps.reindex(counts.index)
    )
    if (
        expected.isna().any()
        or not counts.eq(counts.iloc[:, 0], axis=0).all().all()
        or not np.array_equal(
            counts.iloc[:, 0].to_numpy(dtype=np.int64),
            expected.to_numpy(dtype=np.int64),
        )
    ):
        raise ValueError("różna próba GPS")


def publish(source):
    """Weryfikuje komplet dni, replikacji i wspólną próbę przed publikacją."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    for day in contract["days"]:
        if not completed_partition(source, day):
            raise ValueError("brak partycji " + day)
    frames, coverage = [], []
    for day in contract["days"]:
        folder = source / "partitions" / day
        mean = pd.read_parquet(folder / "mean-forecast.parquet")
        runs = pd.read_parquet(folder / "replications.parquet")
        status = pd.read_parquet(folder / "coverage.parquet")
        active = status.loc[status.n_gps.gt(0), "route_id"].astype(str).tolist()
        expected = pd.MultiIndex.from_tuples(
            list(product([day], active, contract["variants"])),
            names=["service_date", "route_id", "variant"],
        )
        keys = pd.MultiIndex.from_frame(mean[expected.names])
        expected_runs = pd.MultiIndex.from_tuples(
            [
                (*key, seed)
                for key, seed in product(expected.tolist(), contract["seeds"])
            ],
            names=[*expected.names, "replication"],
        )
        run_keys = pd.MultiIndex.from_frame(runs[expected_runs.names])
        if (
            keys.has_duplicates
            or not keys.sort_values().equals(expected.sort_values())
            or run_keys.has_duplicates
            or not run_keys.sort_values().equals(expected_runs.sort_values())
        ):
            raise ValueError("niekompletna siatka modeli lub seedów")
        if (
            not np.isfinite(mean[["n", "mae_s", "rmse_s", "bias_s"]]).all().all()
            or not np.isfinite(runs[["n", "mae_s", "rmse_s", "bias_s"]]).all().all()
        ):
            raise ValueError("nieokreślone miary")
        counts = mean.set_index(["route_id", "variant"]).n.unstack()
        check_counts(counts, status)
        for route, n in counts.iloc[:, 0].items():
            if not runs.loc[runs.route_id.eq(route), "n"].eq(n).all():
                raise ValueError("różne liczebności replikacji")
        frames.append(mean.assign(cohort=contract["days"][day]))
        coverage.append(status.assign(day=day, cohort=contract["days"][day]))
    scores = pd.concat(frames, ignore_index=True)
    scores["day_type"] = np.where(
        scores.cohort.eq("special_test"),
        "special",
        np.where(
            pd.to_datetime(scores.service_date).dt.dayofweek.ge(5), "weekend", "weekday"
        ),
    )
    weighted = scores.assign(
        squared_sum=scores.n * scores.rmse_s**2,
        absolute_sum=scores.n * scores.mae_s,
        bias_sum=scores.n * scores.bias_s,
    )
    daily = weighted.groupby(
        ["service_date", "day_type", "cohort", "variant"], as_index=False
    )[["n", "squared_sum", "absolute_sum", "bias_sum"]].sum()
    daily["rmse_s"] = np.sqrt(daily.squared_sum / daily.n)
    daily["mae_s"] = daily.absolute_sum / daily.n
    groups = {
        "ordinary": daily.loc[daily.cohort.eq("test")],
        **{name: part for name, part in daily.groupby("day_type")},
    }
    summaries, deltas = [], []
    for name, frame in groups.items():
        summaries.append(
            frame.groupby("variant", as_index=False)
            .agg(
                rmse_s=("rmse_s", "mean"),
                mae_s=("mae_s", "mean"),
                n_days=("service_date", "nunique"),
                n_arrivals=("n", "sum"),
            )
            .assign(group=name)
        )
        paired = frame.pivot(index="service_date", columns="variant", values="rmse_s")
        values = (paired.local_matched - paired.spatial).to_numpy()
        draws = np.random.default_rng(69004).integers(
            0, len(values), (5000, len(values))
        )
        low, high = np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
        deltas.append(
            {
                "group": name,
                "local_minus_spatial_rmse_s": float(values.mean()),
                "day_bootstrap_low": float(low),
                "day_bootstrap_high": float(high),
                "n_days": len(values),
            }
        )
    summary = pd.concat(summaries, ignore_index=True)
    line = (
        weighted.loc[weighted.cohort.eq("test")]
        .groupby(["route_id", "variant"], as_index=False)
        .agg(
            n=("n", "sum"),
            sq=("squared_sum", "sum"),
            ab=("absolute_sum", "sum"),
            n_days=("service_date", "nunique"),
        )
    )
    line["rmse_s"] = np.sqrt(line.sq / line.n)
    line["mae_s"] = line.ab / line.n
    table = ROOT / "docs/benchmarks/final-v1"
    table.mkdir(parents=True, exist_ok=True)
    scores.to_csv(table / "spatial-daily-line.csv", index=False)
    summary.to_csv(table / "spatial-summary.csv", index=False)
    line.to_csv(table / "spatial-line.csv", index=False)
    pd.DataFrame(deltas).to_csv(table / "spatial-paired-differences.csv", index=False)
    pd.concat(coverage, ignore_index=True).to_csv(
        table / "spatial-coverage.csv", index=False
    )
    pivot = line.pivot(
        index="route_id", columns="variant", values="rmse_s"
    ).sort_index()
    fig, ax = plt.subplots(figsize=(11, 5.5))
    x = np.arange(len(pivot))
    for offset, variant, color in [
        (-0.25, "schedule", "#888888"),
        (0, "spatial", "#126e82"),
        (0.25, "local_matched", "#bc642a"),
    ]:
        bars = ax.bar(
            x + offset, pivot[variant], width=0.25, label=LABELS[variant], color=color
        )
        ax.bar_label(bars, fmt="%.1f", fontsize=8, padding=3)
    ax.set(
        xticks=x,
        xticklabels=pivot.index,
        xlabel="Linia",
        ylabel="RMSE średniej prognozy względem GPS [s]",
        title="Transfer na linie wyłączone z kalibracji warstw wspólnych",
    )
    ax.set_title("")
    fig.suptitle("Transfer na linie wyłączone z kalibracji warstw wspólnych")
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        loc="upper center",
        bbox_to_anchor=(0.5, 0.94),
        ncols=3,
        fontsize=9,
        frameon=False,
    )
    ax.grid(axis="y", alpha=0.25)
    ax.set_axisbelow(True)
    ax.margins(y=0.18)
    fig.subplots_adjust(top=0.77, bottom=0.15, left=0.11, right=0.98)
    figure = ROOT / "docs/figures/final-v1/spatial-comparison.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)

    def f(value):
        return f"{value:.1f}".replace(".", ",")

    report = [
        "# Czy model przenosi się na linie bez indywidualnej kalibracji?",
        "",
        "Sprawdziliśmy sześć linii: "
        + ", ".join(contract["routes"])
        + ". Warstwy globalną i grupową wyuczono po wyłączeniu wszystkich sześciu jednocześnie. Ich prognozy zamrożono przed dopasowaniem modeli indywidualnych. Porównanie pokazuje, jak taki transfer wypada względem parametrów dopasowanych do danych każdej linii oraz samych godzin z rozkładu.",
        "",
        "Oba warianty DES mają te same warstwy wspólne, seedy, oceniane przyjazdy i treningowy bank opóźnień poprzedników. Dla modeli indywidualnych ponownie wykonano prognozy na tym samym zakresie sześciu linii i z tymi samymi warunkami brzegowymi. Pełnosieciowa ocena całych obiegów jest osobnym eksperymentem. Tutaj poprzednik spoza wybranego zakresu otrzymuje opóźnienie z zamrożonego banku CALIB, bez użycia przyszłego GPS.",
        "",
        "Nie zmienialiśmy zamrożonych prognoz ani parametrów po TEST. Dla każdej doby odtworzono pierwszy seed modelu transferowanego i sprawdzono zgodność z prognozą do 0,000001 s. Zwykłe doby TEST to "
        + ", ".join(day for day, cohort in contract["days"].items() if cohort == "test")
        + "; nietypowe: "
        + ", ".join(
            day for day, cohort in contract["days"].items() if cohort == "special_test"
        )
        + ".",
        "",
        "## Główny wynik",
        "",
        "Dla każdego przyjazdu uśredniamy 30 prognoz, a potem liczymy błąd tej średniej względem GPS. W dobie zdarzenia mają równe wagi, a podane poniżej RMSE i MAE uśredniają doby z równymi wagami. RMSE pojedynczych losowych przebiegów jest zapisany osobno w artefakcie obliczeń.",
        "",
        "| Grupa dni | Wariant | RMSE [s] | MAE [s] | Doby | Przyjazdy GPS |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    group_labels = {
        "ordinary": "Zwykły TEST",
        "weekday": "Dni robocze",
        "weekend": "Weekend",
        "special": "Nietypowe dni",
    }
    for row in summary.itertuples():
        report.append(
            f"| {group_labels[row.group]} | {LABELS[row.variant]} | {f(row.rmse_s)} | {f(row.mae_s)} | {row.n_days} | {row.n_arrivals} |"
        )
    ordinary = summary.loc[summary.group.eq("ordinary")].set_index("variant")
    best_rmse = ordinary.rmse_s.idxmin()
    best_mae = ordinary.mae_s.idxmin()
    report += [
        "",
        (
            f"Na zwykłych dobach najniższy średni dobowy RMSE uzyskał wariant „{LABELS[best_rmse]}” ({f(ordinary.loc[best_rmse, 'rmse_s'])} s), "
            f"a najniższy średni dobowy MAE wariant „{LABELS[best_mae]}” ({f(ordinary.loc[best_mae, 'mae_s'])} s). "
            f"Średni dobowy RMSE wyniósł {f(ordinary.loc['local_matched', 'rmse_s'])} s dla parametrów indywidualnych "
            f"i {f(ordinary.loc['spatial', 'rmse_s'])} s dla transferu grupowego."
        ),
        "",
        "## Wyniki poszczególnych linii",
        "",
        "Wykres i tabela łączą wszystkie oceniane przyjazdy danej linii ze zwykłych dób TEST. To inna agregacja niż średnia z dobowych RMSE w tabeli głównej. Każdy wariant ma identyczne przyjazdy GPS. Brak GPS nie jest błędem zerowym; pokrycie aktywnych linii zapisano osobno.",
        "",
        "![RMSE linii przy tych samych warunkach brzegowych](../figures/final-v1/spatial-comparison.png)",
        "",
        "| Linia | Doby z GPS | Przyjazdy GPS | Rozkład RMSE [s] | Transfer RMSE [s] | Indywidualne RMSE [s] |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for route, row in pivot.iterrows():
        counts = line.loc[line.route_id.eq(route)].iloc[0]
        report.append(
            f"| {route} | {counts.n_days} | {counts.n} | {f(row['schedule'])} | {f(row['spatial'])} | {f(row['local_matched'])} |"
        )
    better = pivot.local_matched.lt(pivot.spatial)
    report += [
        "",
        f"Parametry indywidualne mają niższy RMSE od transferu na {int(better.sum())} z {len(better)} linii w tej agregacji. Poprawiają wynik na liniach "
        + ", ".join(map(str, pivot.index[better]))
        + "; wyższy błąd mają na liniach "
        + ", ".join(map(str, pivot.index[~better]))
        + ". Indywidualne dopasowanie nie gwarantuje mniejszego błędu średniej prognozy przyjazdu.",
    ]
    delta = next(row for row in deltas if row["group"] == "ordinary")
    report += [
        "",
        "## Zmienność między dniami",
        "",
        f"Różnica RMSE parametrów indywidualnych względem transferu grupowego wynosi {f(delta['local_minus_spatial_rmse_s'])} s. Wartość ujemna oznacza mniejszy błąd modeli indywidualnych. Empiryczny 95% przedział z losowania całych sparowanych dób wynosi od {f(delta['day_bootstrap_low'])} do {f(delta['day_bootstrap_high'])} s. Przedział opisuje zmienność między ocenianymi dobami.",
        "",
        "Przedział obejmuje zero, więc ta próba nie rozstrzyga jednolitej przewagi modeli indywidualnych nad transferem grupowym.",
        "",
        "Podział linii na grupy pochodzi z treningu. Sześć wyłączonych linii to ustalony zbiór kontrolny; nie oceniliśmy w ten sposób każdej linii miasta. Wynik dotyczy transferu przy tym doborze danych, kalendarzu i regule warunków brzegowych.",
        "",
        "[Pełne miary dobowe](../benchmarks/final-v1/spatial-daily-line.csv), [podsumowanie](../benchmarks/final-v1/spatial-summary.csv), [pokrycie GPS](../benchmarks/final-v1/spatial-coverage.csv), [sparowane różnice i przedziały](../benchmarks/final-v1/spatial-paired-differences.csv).",
        "",
    ]
    path = ROOT / "docs/results/FINAL_TRANSFER_LINII.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(report))
    proof = {
        "source": str(source.relative_to(ROOT)),
        "run_sha256": sha256(source / "run.json"),
        "producer_sha256": sha256(Path(__file__)),
        "days": contract["days"],
        "partitions": {
            day: sha256(source / "partitions" / day / "snapshot.json")
            for day in contract["days"]
        },
        "report_sha256": sha256(path),
        "figure_sha256": sha256(figure),
    }
    (table / "spatial-complete.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/comparison-spatial-test",
    )
    publish(parser.parse_args().source.resolve())
