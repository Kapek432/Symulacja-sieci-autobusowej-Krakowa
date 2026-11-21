"""Publikuje szczegółowe błędy TEST, zwycięstwa linii i wrażliwość na jakość GPS."""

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
    "schedule": "Rozkład",
    "m3": "Pełny DES",
    "no_u": "DES bez wspólnych zakłóceń",
    "no_chains": "DES z rozciętymi obiegami",
    "ar": "AR",
    "empirical": "Model empiryczny",
}
VARIANTS = list(LABELS)
SUMS = ["n", "sum_abs_s", "sum_sq_s2", "sum_error_s"]
SCOPES = {
    "all": "Pełna próba",
    "without_reversed_arrivals": "Bez podejrzanych przyjazdów końcowych",
    "without_reversed_trips": "Bez obu kursów każdej odwróconej pary",
    "without_disjoint_trips": "Bez obu kursów par z rozłącznymi przedziałami",
}


def rank_lines(frame, variants):
    """Zlicza punktowe zwycięstwa RMSE, remisy numeryczne 1e-6 s i wsparcie 200/3."""
    rows = []
    for route, part in frame.groupby("route_id", sort=True):
        if part.variant.duplicated().any():
            raise ValueError("powtórzone warianty linii")
        if part.n.nunique() != 1 or part.n_days.nunique() != 1:
            raise ValueError("różne wsparcie modeli linii")
        record = {
            "route_id": route,
            "n": int(part.n.iloc[0]),
            "n_days": int(part.n_days.iloc[0]),
            "qualified_support": bool(
                part.n.iloc[0] >= 200 and part.n_days.iloc[0] >= 3
            ),
        }
        if (
            set(part.variant) != set(variants)
            or not np.isfinite(part.rmse_s.to_numpy(float)).all()
        ):
            record.update(
                status="incomplete_variants",
                winning_variants="",
                n_tied_best=0,
                best_rmse_s=np.nan,
                best_gap_s=np.nan,
            )
        else:
            best = float(part.rmse_s.min())
            ordered = np.sort(part.rmse_s.to_numpy(float))
            winning = (
                part.loc[np.abs(part.rmse_s - best) <= 1e-6, "variant"]
                .sort_values()
                .tolist()
            )
            record.update(
                status="complete",
                winning_variants="|".join(winning),
                n_tied_best=len(winning),
                best_rmse_s=best,
                best_gap_s=float(ordered[1] - ordered[0])
                if len(ordered) > 1
                else np.nan,
            )
        rows.append(record)
    result = pd.DataFrame(rows)
    counts = []
    for scope, selected in [
        ("all_complete", result.loc[result.status.eq("complete")]),
        (
            "qualified",
            result.loc[result.status.eq("complete") & result.qualified_support],
        ),
    ]:
        for variant in variants:
            wins = selected.winning_variants.str.split("|").apply(
                lambda v, variant=variant: variant in v
            )
            counts.append(
                {
                    "support_scope": scope,
                    "variant": variant,
                    "n_sole_wins": int((wins & selected.n_tied_best.eq(1)).sum()),
                    "n_tied_wins": int((wins & selected.n_tied_best.gt(1)).sum()),
                    "n_lines": len(selected),
                }
            )
    return result, pd.DataFrame(counts)


def aggregate(frame, keys):
    """Łączy doby przez sumy błędów, bez średniej z RMSE o różnych liczebnościach."""
    totals = frame.groupby(keys)[SUMS].sum()
    support = frame.groupby(keys).day.nunique().rename("n_days")
    result = totals.join(support).reset_index()
    result["mae_s"] = result.sum_abs_s / result.n
    result["rmse_s"] = np.sqrt(result.sum_sq_s2 / result.n)
    result["bias_s"] = result.sum_error_s / result.n
    result["qualified_support"] = result.n.ge(200) & result.n_days.ge(3)
    return result


def group_days(days):
    """Zachowuje zwykłe dni, ich roboczy/weekendowy podział oraz doby nietypowe."""
    return {
        "ordinary": [d for d, c in days.items() if c == "test"],
        "weekday": [
            d for d, c in days.items() if c == "test" and pd.Timestamp(d).dayofweek < 5
        ],
        "weekend": [
            d for d, c in days.items() if c == "test" and pd.Timestamp(d).dayofweek >= 5
        ],
        "special": [d for d, c in days.items() if c == "special_test"],
    }


def quality_summary(quality, groups):
    """Równe wagi dni i sparowany bootstrap różnicy pełnego DES i rozkładu."""
    rows = []
    for name, days in groups.items():
        current = quality.loc[quality.day.isin(days)]
        for (scope, variant), frame in current.groupby(
            ["quality_scope", "variant"], sort=True
        ):
            frame = frame.set_index("day").reindex(days)
            if frame.rmse_s.isna().any():
                raise ValueError("brak doby porównania jakości")
            rows.append(
                {
                    "group": name,
                    "quality_scope": scope,
                    "variant": variant,
                    "n_days": len(days),
                    "n": int(frame.n.sum()),
                    "mean_daily_rmse_s": float(frame.rmse_s.mean()),
                    "mean_daily_mae_s": float(frame.mae_s.mean()),
                    "mean_daily_bias_s": float(frame.bias_s.mean()),
                }
            )
    summary = pd.DataFrame(rows)
    intervals = []
    for name, days in groups.items():
        for scope in SCOPES:
            q = (
                quality.loc[quality.day.isin(days) & quality.quality_scope.eq(scope)]
                .pivot(index="day", columns="variant", values="rmse_s")
                .reindex(days)
            )
            delta = (q.m3 - q.schedule).to_numpy(float)
            draws = np.random.default_rng(69008).integers(
                0, len(days), (5000, len(days))
            )
            lo, hi = np.quantile(delta[draws].mean(axis=1), [0.025, 0.975])
            intervals.append(
                {
                    "group": name,
                    "quality_scope": scope,
                    "rmse_m3_minus_schedule_s": float(delta.mean()),
                    "ci95_lo_s": float(lo),
                    "ci95_hi_s": float(hi),
                }
            )
    return summary, pd.DataFrame(intervals)


def publish(source):
    """Wymaga pełnych źródeł, wspólnej próby i dokładnego odtworzenia głównego TEST."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    reference = source.parent / "comparison-test/run.json"
    ref = json.loads(reference.read_text())["identity"]
    if (
        sha256(reference) != contract["reference_run_sha256"]
        or ref["days"] != contract["days"]
        or ref["seeds"] != contract["seeds"]
    ):
        raise ValueError("inne odniesienie niż główny TEST")
    frames, quality, checks, coverage, manifests = [], [], [], [], {}
    for day, cohort in contract["days"].items():
        if not completed_partition(source, day):
            raise ValueError("brak doby " + day)
        p = source / "partitions" / day
        frame = pd.read_parquet(p / "strata.parquet")
        q = pd.read_parquet(p / "quality.parquet")
        check = pd.read_parquet(p / "reproduction.parquet")
        for table in [frame, q]:
            if not table.day.eq(day).all() or not table.cohort.eq(cohort).all():
                raise ValueError("inna doba/kohorta")
            if (
                not np.isfinite(
                    table[SUMS + ["rmse_s", "mae_s", "bias_s"]].to_numpy(float)
                ).all()
                or not table.n.gt(0).all()
            ):
                raise ValueError("niepoprawne metryki")
        cells = frame.groupby(["kind", "cell"]).agg(
            n_variants=("variant", "nunique"), n_values=("n", "nunique")
        )
        if (
            not cells.n_variants.eq(6).all()
            or not cells.n_values.eq(1).all()
            or frame.duplicated(["kind", "cell", "variant"]).any()
        ):
            raise ValueError("różne wsparcie warstw")
        if (
            len(q) != 24
            or set(q.quality_scope) != set(SCOPES)
            or q.groupby("quality_scope").n.nunique().ne(1).any()
        ):
            raise ValueError("różne wsparcie masek jakości")
        if (
            len(check) != 6
            or set(check.variant) != set(VARIANTS)
            or not np.isfinite(check.max_error_s.to_numpy(float)).all()
            or not check.max_error_s.between(0, 1e-6).all()
        ):
            raise ValueError("brak odtworzenia TEST")
        n = int(check.n_arrivals.iloc[0])
        whole = frame.loc[frame.kind.eq("all")]
        if len(whole) != 6 or not whole.n.eq(n).all():
            raise ValueError("inna liczebność głównej próby")
        frames.append(frame)
        quality.append(q)
        checks.append(check.assign(day=day))
        coverage.append(
            pd.read_parquet(
                source.parent / "comparison-test/partitions" / day / "coverage.parquet"
            ).assign(day=day, cohort=cohort)
        )
        manifests[day] = sha256(p / "snapshot.json")
    daily = pd.concat(frames, ignore_index=True)
    quality = pd.concat(quality, ignore_index=True)
    coverage = pd.concat(coverage, ignore_index=True)
    groups = group_days(contract["days"])
    summaries = []
    for group, days in groups.items():
        summaries.append(
            aggregate(
                daily.loc[daily.day.isin(days)], ["kind", "cell", "variant"]
            ).assign(group=group)
        )
    strata = pd.concat(summaries, ignore_index=True)
    line = strata.loc[strata.group.eq("ordinary") & strata.kind.eq("route")].rename(
        columns={"cell": "route_id"}
    )
    ranks, wins = rank_lines(line, VARIANTS)
    planned = (
        coverage.loc[coverage.cohort.eq("test")]
        .groupby("route_id")
        .n_gps.sum()
        .rename("n_gps")
        .reset_index()
    )
    route_status = planned.merge(
        ranks, on="route_id", how="left", validate="one_to_one"
    )
    route_status["status"] = route_status.status.fillna("no_evaluable_gps")
    qa, intervals = quality_summary(quality, groups)
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    tables = {
        "strata": strata,
        "line-ranks": route_status,
        "wins": wins,
        "quality": qa,
        "quality-intervals": intervals,
        "reproduction": pd.concat(checks, ignore_index=True),
        "coverage": coverage,
    }
    for name, table in tables.items():
        table.to_csv(out / ("detailed-" + name + ".csv"), index=False)
    figure = ROOT / "docs/figures/final-v1/test-detailed-errors.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), layout="constrained")
    ordinary = strata.loc[strata.group.eq("ordinary")]
    for ax, kind, title in zip(
        axes,
        ["hour", "position"],
        [
            "Podział według planowej godziny przyjazdu",
            "Podział według położenia w kursie",
        ],
        strict=True,
    ):
        for variant, label in LABELS.items():
            part = ordinary.loc[
                ordinary.kind.eq(kind) & ordinary.variant.eq(variant)
            ].copy()
            part["x"] = part.cell.astype(int)
            part = part.sort_values("x")
            values = part.rmse_s.where(part.qualified_support)
            ax.plot(part.x, values, marker="o", ms=3, lw=1, label=label)
        ax.set_title(title)
        ax.set_ylabel("RMSE średniej prognozy [s]")
        ax.grid(alpha=0.2)
        if kind == "hour":
            ax.set_xticks(range(0, 24, 3))
            ax.set_xlabel("Godzina lokalna z rozkładu")
        else:
            ax.set_xticks(range(5), ["0-20%", "20-40%", "40-60%", "60-80%", "80-100%"])
            ax.set_xlabel("Położenie w planowej kolejności przystanków")
    fig.legend(
        *axes[0].get_legend_handles_labels(),
        loc="outside upper center",
        ncols=3,
        fontsize=9,
    )
    fig.savefig(figure, dpi=160)
    plt.close(fig)
    win_lines = []
    for variant in VARIANTS:
        a = wins.loc[
            wins.support_scope.eq("all_complete") & wins.variant.eq(variant)
        ].iloc[0]
        b = wins.loc[
            wins.support_scope.eq("qualified") & wins.variant.eq(variant)
        ].iloc[0]
        win_lines.append(
            f"| {LABELS[variant]} | {a.n_sole_wins} | {a.n_tied_wins} | {b.n_sole_wins} | {b.n_tied_wins} |"
        )
    qa_lines = []
    ordinary_qa = qa.loc[qa.group.eq("ordinary")]
    for scope, label in SCOPES.items():
        part = (
            ordinary_qa.loc[ordinary_qa.quality_scope.eq(scope)]
            .set_index("variant")
            .loc[VARIANTS]
        )
        qa_lines.append(
            "| "
            + label
            + " | "
            + str(int(part.n.iloc[0]))
            + " | "
            + " | ".join(f"{v:.2f}" for v in part.mean_daily_rmse_s)
            + " |"
        )
    qualified = int(ranks.qualified_support.sum())
    n_ties = int(ranks.n_tied_best.gt(1).sum())
    near = int(ranks.best_gap_s.le(1).sum())
    no_gps = int(route_status.status.eq("no_evaluable_gps").sum())
    matrix = line.pivot(index="route_id", columns="variant", values="rmse_s").reindex(
        columns=VARIANTS
    )
    sample_lines = []
    for route in ["124", "144", "169", "173", "174", "179"]:
        if route in matrix.index:
            sample_lines.append(
                "| "
                + route
                + " | "
                + " | ".join(f"{v:.2f}" for v in matrix.loc[route])
                + " |"
            )
    hourly = ordinary.loc[ordinary.kind.eq("hour")].pivot(
        index="cell", columns="variant", values="rmse_s"
    )
    position = ordinary.loc[ordinary.kind.eq("position")].pivot(
        index="cell", columns="variant", values="rmse_s"
    )
    full_qa = ordinary_qa.loc[ordinary_qa.quality_scope.eq("all")].set_index("variant")
    filtered_qa = ordinary_qa.loc[
        ordinary_qa.quality_scope.eq("without_reversed_trips")
    ].set_index("variant")
    interval = intervals.loc[
        intervals.group.eq("ordinary") & intervals.quality_scope.eq("all")
    ].iloc[0]
    hourly_comment = (
        "Wyniki poszczególnych godzin należy oceniać razem z ich liczebnościami."
    )
    if {"16", "23"}.issubset(hourly.index):
        hourly_comment = f"Przykładowo dla planowych przyjazdów o godzinie 16 pełny DES ma RMSE {hourly.loc['16', 'm3']:.1f} s wobec {hourly.loc['16', 'schedule']:.1f} s rozkładu, a o godzinie 23 odpowiednio {hourly.loc['23', 'm3']:.1f} s i {hourly.loc['23', 'schedule']:.1f} s. Przewaga zależy więc od pory dnia."
    position_comment = "Wyniki położenia należy oceniać razem z pokryciem części kursu."
    if {"0", "4"}.issubset(position.index):
        position_comment = f"RMSE pełnego DES wynosi {position.loc['0', 'm3']:.1f} s w pierwszej piątej kursu i {position.loc['4', 'm3']:.1f} s w ostatniej."
    ordinary_days = sorted(d for d, c in contract["days"].items() if c == "test")
    ordinary_text = ", ".join(ordinary_days)
    report = f"""# Szczegółowa końcowa ocena modeli i kontrola jakości GPS

Porównaliśmy te same sześć zamrożonych modeli na {len(contract["days"])} dobach TEST i tych samych 30 seedach. Uzupełniamy [główną ocenę](FINAL_TEST_MODELI.md) o zliczenie najniższych błędów linii, godziny, kierunki i części kursu. Osobno sprawdzamy wpływ par o niespójnych czasach GPS opisanych w [audycie chronologii](FINAL_AUDYT_CHRONOLOGII.md). Nie zmieniamy parametrów ani wyboru dokonanego na SELECT.

## Który model ma najniższy RMSE na liniach

Dla każdej linii łączymy błędy średnich prognoz ze zwykłych dób TEST ({ordinary_text}), nadając równą wagę każdemu przyjazdowi. RMSE liczymy z sum kwadratów i liczby przyjazdów; nie uśredniamy bez wag RMSE dni o różnych liczebnościach. W tej tabeli jednostką zliczenia jest linia. W głównym rankingu całej sieci jednostką ważenia pozostaje doba, więc oba rankingi mogą mieć inną kolejność.

Pełne wyniki sześciu wariantów ma {len(ranks)} linii. Dla {qualified} z nich próba obejmuje co najmniej 200 przyjazdów i trzy różne zwykłe doby; pokazujemy tę kontrolę oddzielnie, bez ukrywania pozostałych linii. Liczba linii z rozkładów zwykłego TEST bez ocenialnego GPS wynosi {no_gps}. Próg remisu numerycznego wynosi 0,000001 s i nie oznacza równoważności statystycznej. Remisy dotyczą {n_ties} linii, a różnica między dwoma najniższymi wynikami nie przekracza jednej sekundy na {near} liniach.

| Model | Samodzielnie najniższy RMSE: wszystkie linie | Wspólnie najniższy | Samodzielnie: próba >=200 i >=3 doby | Wspólnie: próba >=200 i >=3 doby |
| --- | ---: | ---: | ---: | ---: |
{chr(10).join(win_lines)}

Pełny DES nie jest najdokładniejszy na większości linii. Częściej najniższy RMSE uzyskują wariant bez wspólnych zakłóceń, AR lub wariant z rozciętymi obiegami. Porównanie liczy każdą linię raz; linia z niewielką liczbą obserwacji ma tu taki sam głos jak linia z tysiącami przyjazdów, dlatego obok są wyniki dla mocniej pokrytej próby.

Wspólne zwycięstwo zliczamy przy każdym remisującym wariancie. Liczby zwycięstw są opisowe: nie dowodzą istotnej przewagi, a wielkość różnicy i liczebność każdej linii są w tabeli źródłowej.

### Przykłady sześciu wcześniej badanych linii

Tabela pokazuje RMSE średniej prognozy [s] na tych samych zwykłych dobach TEST. To przykłady z szerokiego porównania, nie cała próba.

| Linia | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(sample_lines)}

## Pora dnia, kierunek i położenie w kursie

![Błędy według godziny i części kursu](../figures/final-v1/test-detailed-errors.png)

Na wykresie łączymy przyjazdy zwykłych dób z równą wagą zdarzeń. Pokazujemy komórki mające co najmniej 200 przyjazdów i trzy doby; pozostałe mają jawną flagę w tabelach i nie tworzą punktu wykresu. Godzina pochodzi z planowego przyjazdu, modulo 24 h, z zachowaniem przypisania doby obsługi. Położenie to udział pozycji przystanku w pełnej sekwencji kursu, nie odległość w kilometrach; końcowy przystanek należy do przedziału 80-100%.

{hourly_comment} {position_comment} Grupy różnią się jednak także składem linii, kursów i pokryciem GPS; sam wykres nie oddziela przyczyn tego wzrostu.

W tabeli `detailed-strata.csv` są też godziny, kierunki i położenia osobno dla każdej linii, z N i liczbą dni. Kierunek 0/1 jest etykietą GTFS danej linii, a nie wspólnym kierunkiem geograficznym całego miasta. Nie interpretujemy połączenia kierunków 0 różnych linii jako jazdy na północ czy do centrum. Doby nietypowe, zwykłe robocze i weekendy pozostają osobnymi grupami.

## Wrażliwość oceny na niespójną chronologię GPS

Każdy wariant otrzymuje dokładnie te same maski, wyznaczone bez patrzenia na błędy modeli. Usuwamy kolejno tylko podejrzane przyjazdy końcowe albo oba całe kursy każdej odwróconej pary. Ostatni wariant usuwa oba kursy tylko wtedy, gdy przedziały niepewności końców są rozłączne. Wartości poniżej to średnie dobowe RMSE średniej prognozy [s], tak samo jak w głównej ocenie; N jest łączną liczbą przyjazdów zwykłych dób TEST.

| Próba | Przyjazdy N | Rozkład | Pełny DES | Bez wspólnych zakłóceń | Rozcięte obiegi | AR | Empiryczny |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(qa_lines)}

Po wyłączeniu obu kursów odwróconych par średni dobowy RMSE pełnego DES zmienia się z {full_qa.loc["m3", "mean_daily_rmse_s"]:.2f} s na {filtered_qa.loc["m3", "mean_daily_rmse_s"]:.2f} s, a rozkładu z {full_qa.loc["schedule", "mean_daily_rmse_s"]:.2f} s na {filtered_qa.loc["schedule", "mean_daily_rmse_s"]:.2f} s. W tej kontroli nie zmienia się kolejność sześciu modeli według średniego dobowego RMSE. W pełnej próbie różnica pełny DES minus rozkład wynosi {interval.rmse_m3_minus_schedule_s:.2f} s, z 95% przedziałem bootstrapu dni [{interval.ci95_lo_s:.2f}; {interval.ci95_hi_s:.2f}] s. Przedział obejmuje zero, więc niższy wynik punktowy nie stanowi mocnego potwierdzenia przewagi między dniami.

Przedziały różnicy pełny DES minus rozkład w każdej próbie są w tabeli `detailed-quality-intervals.csv`: 5000 losowań całych sparowanych dób, seed 69008. Zmiana zbioru ocenianych przyjazdów nie jest zmianą modelu. Stabilność tej oceny po odrzuceniu kursów nie dowodzi, że ponownie dopasowane parametry byłyby identyczne. W CALIB również występują te przypadki; [audyt](FINAL_AUDYT_CHRONOLOGII.md) podaje przecięcie z rzeczywistym wsparciem funkcji celu.

## Odtwarzalność i zakres

Każda doba odtwarza n/MAE/RMSE/bias dla wszystkich linii, sześciu modeli, 30 replikacji i średnich prognoz głównego TEST do 1e-6 s. Wyniki po godzinach i kierunkach są dodatkowymi analizami znanych już dób TEST, a nie nowym testem niezależnym od wcześniejszych wyników. Nie używają rzeczywistego wcześniejszego opóźnienia do aktualizacji prognozy AR; wszystkie prognozy są bez ocenianego GPS na wejściu modelu.

Polecenia: `uv run python tools/calibration/run_final_detailed.py --jobs 2` i `uv run python tools/reports/publish_final_detailed.py`. Dane lokalne: `data/processed/final-v1/comparison-detailed-test-v1`. [Warstwy i liczebności](../benchmarks/final-v1/detailed-strata.csv), [ranking każdej linii](../benchmarks/final-v1/detailed-line-ranks.csv), [zliczenie zwycięstw](../benchmarks/final-v1/detailed-wins.csv), [analiza jakości](../benchmarks/final-v1/detailed-quality.csv), [przedziały różnic](../benchmarks/final-v1/detailed-quality-intervals.csv), [odtworzenie głównego TEST](../benchmarks/final-v1/detailed-reproduction.csv), [statusy GPS](../benchmarks/final-v1/detailed-coverage.csv), [manifest publikacji](../benchmarks/final-v1/detailed-sources.json).
"""
    target = ROOT / "docs/results/FINAL_POROWNANIE_SZCZEGOLOWE.md"
    target.write_text(report)
    proof = {
        "run_sha256": sha256(source / "run.json"),
        "partitions": manifests,
        "publisher_sha256": sha256(Path(__file__)),
        "files": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in [
                target,
                figure,
                *[out / ("detailed-" + n + ".csv") for n in tables],
            ]
        },
    }
    (out / "detailed-sources.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/comparison-detailed-test-v1",
    )
    publish(parser.parse_args().source)
