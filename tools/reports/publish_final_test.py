"""Publikuje wynik ukończonego TEST z zamrożonym wyborem modelu DES."""

import argparse
import json
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import yaml

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition

matplotlib.use("Agg")
from matplotlib import pyplot as plt

LABELS = {
    "ar": "AR",
    "m3": "Pełny DES",
    "no_u": "DES bez wspólnych zakłóceń",
    "no_chains": "DES z rozciętymi obiegami",
    "empirical": "Model empiryczny",
    "schedule": "Rozkład",
}
GROUPS = {
    "ordinary_test": "Wszystkie zwykłe doby TEST",
    "weekday": "Zwykłe dni robocze",
    "weekend": "Weekendy",
    "special_test": "Doby nietypowe",
}


def write_panel_data(daily, days, seed_count, summary_sha256, output):
    """Zapisuje statystyki linii i dób dla lokalnego panelu walidacji.

    Args:
        daily: Tabela prognozy średniej z metrykami MAE i RMSE w sekundach według
            doby obsługi, linii i wariantu, z liczebnością n i typem dnia.
        days: Mapa dat ISO do ról test albo special_test.
        seed_count: Liczba replikacji wykorzystanych w prognozie średniej.
        summary_sha256: Skrót manifestu podsumowania TEST.
        output: Ścieżka wynikowego pliku JSON.

    Raises:
        ValueError: Gdy modelom brakuje wyników lub porównano różne próby.
    """
    rows = daily[
        ["service_date", "day_type", "route_id", "variant", "n", "mae_s", "rmse_s"]
    ].copy()
    rows["service_date"] = rows.service_date.astype(str)
    rows["route_id"] = rows.route_id.astype(str)
    keys = ["service_date", "route_id", "variant"]
    counts = rows.groupby(keys[:2]).n.agg(["size", "nunique"])
    day_types = {
        day: "special_test"
        if cohort == "special_test"
        else ("weekend" if pd.Timestamp(day).dayofweek >= 5 else "weekday")
        for day, cohort in sorted(days.items())
    }
    if (
        set(rows.service_date) != set(days)
        or not rows.service_date.map(day_types).eq(rows.day_type).all()
        or set(rows.variant) != set(LABELS)
        or rows.duplicated(keys).any()
        or not counts["size"].eq(len(LABELS)).all()
        or not counts["nunique"].eq(1).all()
        or not rows.n.gt(0).all()
    ):
        raise ValueError("niekompletny lub nieporównywalny zestaw wyników panelu")
    # Sumy wystarczają do agregacji błędów, bez udostępniania przyjazdów.
    rows["sum_abs_s"] = rows.n * rows.mae_s
    rows["sum_sq_s2"] = rows.n * rows.rmse_s.pow(2)
    sums = rows[["sum_abs_s", "sum_sq_s2"]].to_numpy(dtype=float, na_value=np.nan)
    if not np.isfinite(sums).all() or (sums < 0).any():
        raise ValueError("nieprawidłowe sumy błędów w wynikach panelu")
    rows = rows.drop(columns=["mae_s", "rmse_s"]).sort_values(keys)
    metadata = {
        "schema_version": 1,
        "test_summary_sha256": summary_sha256,
        "replications": seed_count,
        "days": day_types,
        "models": LABELS,
    }
    header = json.dumps(metadata, ensure_ascii=False, allow_nan=False)
    serialized = (
        json.dumps(row, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
        for row in rows.to_dict("records")
    )
    output.write_text(header[:-1] + ',\n"rows":[\n' + ",\n".join(serialized) + "\n]}\n")


def publish(run, decision_path):
    """Sprawdza kompletność wyników i zapisuje tabele, wykres oraz opis do raportu."""
    decision = yaml.safe_load(decision_path.read_text())
    record = json.loads((run / "run.json").read_text())["identity"]
    if record["decision_sha256"] != sha256(decision_path):
        raise ValueError("inna decyzja niż przy ocenie TEST")
    if record["chosen_des_variant"] != decision["chosen_des_variant"]:
        raise ValueError("zmieniony wybór DES")
    days = record["days"]
    if not all(completed_partition(run, d) for d in [*days, "summary"]):
        raise ValueError("najpierw dokończ wszystkie doby TEST")
    summary = run / "partitions/summary"
    verify_snapshot(summary)
    scores = pd.read_parquet(summary / "metrics.parquet")
    daily = pd.read_parquet(summary / "daily-line-metrics.parquet")
    for day in days:
        part = run / "partitions" / day
        mean = pd.read_parquet(part / "mean-forecast.parquet")
        reps = pd.read_parquet(part / "replications.parquet")
        counts = mean.groupby("variant").n.sum()
        replica_counts = reps.groupby(["variant", "replication"]).n.sum()
        if len(counts) != 6 or counts.nunique() != 1 or replica_counts.nunique() != 1:
            raise ValueError("niezgodna wspólna próba wariantów")
        if len(replica_counts) != 6 * len(record["seeds"]):
            raise ValueError("niepełne replikacje TEST")
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    summary_sha256 = sha256(summary / "snapshot.json")
    write_panel_data(
        daily, days, len(record["seeds"]), summary_sha256, out / "test-panel.json"
    )
    scores.to_csv(out / "test-metrics.csv", index=False)
    # Wynik linii łączy zdarzenia zwykłych dób, więc każda oceniona obserwacja ma tę samą wagę.
    line = daily.loc[daily.cohort.eq("test")].copy()
    line["sum_sq_s2"] = line.n * line.rmse_s.pow(2)
    combined = line.groupby(["route_id", "variant"], as_index=False)[
        ["n", "sum_sq_s2"]
    ].sum()
    combined["rmse_s"] = np.sqrt(combined.sum_sq_s2 / combined.n)
    combined.to_csv(out / "test-line-rmse.csv", index=False)
    matrix = combined.pivot(
        index="route_id", columns="variant", values="rmse_s"
    ).dropna()
    winning = matrix.eq(matrix.min(axis=1), axis=0)
    winners = winning.sum().rename_axis("variant").reset_index(name="n_lowest_rmse")
    winners["ties_included"] = True
    winners.to_csv(out / "test-line-winners.csv", index=False)

    figure_dir = ROOT / "docs/figures/final-v1"
    figure_dir.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), layout="constrained")
    for ax, group in zip(axes, ["ordinary_test", "special_test"], strict=True):
        frame = scores.loc[scores.group.eq(group)].sort_values("mean_daily_rmse_s")
        bars = ax.barh(
            [LABELS[v] for v in frame.variant],
            frame.mean_daily_rmse_s,
            color=[
                "#146d87" if v == decision["chosen_des_variant"] else "#9cacb7"
                for v in frame.variant
            ],
        )
        ax.bar_label(
            bars,
            labels=[f"{v:.1f}".replace(".", ",") for v in frame.mean_daily_rmse_s],
            padding=4,
        )
        ax.invert_yaxis()
        ax.set_xlim(0, float(frame.mean_daily_rmse_s.max()) * 1.2)
        ax.set_xlabel("Średni dobowy RMSE średniej prognozy [s]")
        ax.set_title(GROUPS[group])
    figure = figure_dir / "test-model-comparison.png"
    fig.savefig(figure, dpi=180)
    plt.close(fig)

    ordinary = scores.loc[scores.group.eq("ordinary_test")].set_index("variant")
    selected = ordinary.loc[decision["chosen_des_variant"]]
    rank = scores.loc[scores.group.eq("ordinary_test")].sort_values("mean_daily_rmse_s")
    model_sha = decision["selected_model_snapshot_sha256"]
    arrival_count = f"{int(selected.n_arrivals):,}".replace(",", " ")
    ordinary_days = [d for d, group in sorted(days.items()) if group == "test"]
    special_days = [d for d, group in sorted(days.items()) if group == "special_test"]
    weekday_n = sum(pd.Timestamp(day).dayofweek < 5 for day in ordinary_days)
    ordinary_text = ", ".join(ordinary_days)
    special_text = ", ".join(special_days)
    text = [
        "# Końcowa ocena modeli na TEST",
        "",
        f"Po wyborze konfiguracji DES na SELECT oceniliśmy zamrożony model na {len(ordinary_days)} zwykłych dobach TEST ({ordinary_text}). Próba obejmuje {arrival_count} poprawnych przyjazdów GPS. Osobną grupę dób nietypowych tworzą {special_text}. W każdym wariancie i dobie użyliśmy 30 replikacji oraz identycznych kluczy przyjazdów GPS.",
        "",
        "Podstawową prognozą jest średnia opóźnienia danego przyjazdu po 30 replikacjach. RMSE i MAE obliczamy z błędów tych średnich. W obrębie doby każde zdarzenie ma równą wagę, a w wyniku całej kohorty każda doba waży tyle samo. Tabele dobowych replikacji pozwalają również ocenić błędy losowych przebiegów.",
        "",
        "![Porównanie błędów na TEST](../figures/final-v1/test-model-comparison.png)",
        "",
        "| Model | Średni dobowy RMSE [s] | Średni dobowy MAE [s] |",
        "| --- | ---: | ---: |",
    ]
    for row in rank.itertuples():
        text.append(
            f"| {LABELS[row.variant]} | {row.mean_daily_rmse_s:.2f} | {row.mean_daily_mae_s:.2f} |".replace(
                ".", ","
            )
        )
    text += [
        "",
        "## Wyniki według rodzaju dnia",
        "",
        "| Rodzaj dnia | Model | Doby | Przyjazdy | RMSE [s] | MAE [s] |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for group in ["weekday", "weekend", "special_test"]:
        frame = scores.loc[scores.group.eq(group)]
        for row in frame.itertuples():
            text.append(
                f"| {GROUPS[group]} | {LABELS[row.variant]} | {row.n_days} | {row.n_arrivals} | {row.mean_daily_rmse_s:.2f} | {row.mean_daily_mae_s:.2f} |".replace(
                    ".", ","
                )
            )
    des_gain = (
        100
        * (ordinary.loc["schedule", "mean_daily_rmse_s"] - selected.mean_daily_rmse_s)
        / ordinary.loc["schedule", "mean_daily_rmse_s"]
    )
    des_vs_ar = selected.mean_daily_rmse_s - ordinary.loc["ar", "mean_daily_rmse_s"]
    change = "niższy" if des_gain >= 0 else "wyższy"
    rmse_text = f"{selected.mean_daily_rmse_s:.2f}".replace(".", ",")
    mae_text = f"{selected.mean_daily_mae_s:.2f}".replace(".", ",")
    gain_text = f"{abs(des_gain):.2f}".replace(".", ",")
    ar_difference = f"{des_vs_ar:+.2f}".replace(".", ",")
    interpretation = []
    for group in ["weekday", "weekend", "special_test"]:
        values = scores.loc[scores.group.eq(group)].set_index("variant")
        own = values.loc[decision["chosen_des_variant"]]
        reference = values.loc["schedule"]
        numbers = [
            f"{value:.2f}".replace(".", ",")
            for value in [
                own.mean_daily_rmse_s,
                reference.mean_daily_rmse_s,
                own.mean_daily_mae_s,
                reference.mean_daily_mae_s,
            ]
        ]
        interpretation.append(
            f"{GROUPS[group]}: RMSE pełnego DES wyniósł {numbers[0]} s, a rozkładu {numbers[1]} s. MAE wyniósł odpowiednio {numbers[2]} s i {numbers[3]} s."
        )
    schedule_mae = f"{ordinary.loc['schedule', 'mean_daily_mae_s']:.2f}".replace(
        ".", ","
    )
    ablated_rmse = f"{ordinary.loc['no_chains', 'mean_daily_rmse_s']:.2f}".replace(
        ".", ","
    )
    text += [
        "",
        "## Odczyt wyniku",
        "",
        f"Wybrany na SELECT pełny DES osiągnął RMSE {rmse_text} s i MAE {mae_text} s na zwykłych dobach TEST. RMSE DES jest o {gain_text}% {change} od RMSE rozkładu. Różnica RMSE DES minus AR wynosi {ar_difference} s.",
        "",
        *[line for paragraph in interpretation for line in [paragraph, ""]],
        f"Wariant z rozciętymi obiegami uzyskał na zwykłym TEST RMSE {ablated_rmse} s. Porównanie z pełnym DES pozwala ocenić wpływ przekazywania opóźnień na błąd średniej prognozy. Pełny DES pozostaje wariantem wybranym wcześniej na SELECT. Wynik ablacji jest częścią oceny mechanizmów modelu.",
        "",
        f"MAE pełnego DES i rozkładu w zwykłych dniach wynosi odpowiednio {mae_text} s i {schedule_mae} s. RMSE silniej uwzględnia duże odchylenia.",
        "",
        f"Próba obejmuje {weekday_n} zwykłych dni roboczych i {len(ordinary_days) - weekday_n} weekendowych. Wyniki opisują te obserwowane doby. Porównanie linii waży wszystkie zdarzenia zwykłego TEST jednakowo; liczba zwycięstw modeli według tej miary może różnić się od rankingu z równą wagą dób.",
        "",
        f"Model i decyzję utrwalono przed otwarciem TEST w migawce o SHA `{model_sha}`. Wariant DES został wybrany z porównania pełnego DES i wariantu bez wspólnych zakłóceń na SELECT. Ocena TEST użyła także AR, modelu empirycznego, rozkładu i wariantu z rozciętymi obiegami.",
        "",
        "[Tabele i sumy kontrolne](../benchmarks/final-v1/test-complete.json), [metryki kohort](../benchmarks/final-v1/test-metrics.csv), [RMSE według linii](../benchmarks/final-v1/test-line-rmse.csv), [zliczenie najniższych RMSE](../benchmarks/final-v1/test-line-winners.csv).",
        "",
        "[Odtworzenie publikacji końcowej](../../README.md#odtworzenie-końcowych-wyników).",
        "",
    ]
    report = ROOT / "docs/results/FINAL_TEST_MODELI.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(text))
    result = {
        "chosen_des_variant": decision["chosen_des_variant"],
        "model_sha256": model_sha,
        "test_run_sha256": sha256(run / "run.json"),
        "test_summary_sha256": summary_sha256,
        "daily_snapshots": {
            d: sha256(run / "partitions" / d / "snapshot.json") for d in days
        },
        "metrics": scores.to_dict("records"),
        "figure_sha256": sha256(figure),
        "report_sha256": sha256(report),
        "producer_sha256": sha256(Path(__file__).resolve()),
    }
    (out / "test-complete.json").write_text(json.dumps(result, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run", type=Path, default=ROOT / "data/processed/final-v1/comparison-test"
    )
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    args = parser.parse_args()
    publish(args.run.resolve(), args.decision.resolve())
