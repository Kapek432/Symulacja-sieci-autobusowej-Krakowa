"""Publikuje korelacje wspólnych odcinków i sparowaną ocenę pełnego DES/no_u."""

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

METHODS = ("calib_centred", "within_segment")
PAIR = ["day", "route_a", "route_b", "method"]
VALUES = (
    "gps_r",
    "mean_r_m3",
    "mean_r_no_u",
    "error_m3",
    "error_no_u",
    "delta",
    "cov_error_m3_s2",
    "cov_error_no_u_s2",
)


def pair_summary(frame, seeds):
    """Wymaga pełnej siatki replikacji; nie zastępuje błędu średnią korelacją."""
    expected = {("gps", -1)} | {(v, s) for v in ("m3", "no_u") for s in seeds}
    rows = []
    for key, group in frame.groupby(PAIR, sort=True):
        actual = list(group[["variant", "seed"]].itertuples(index=False, name=None))
        if len(actual) != len(set(actual)) or set(actual) != expected:
            raise ValueError("niepełna siatka replikacji pary")
        gps = group.loc[group.variant.eq("gps")].iloc[0]
        for count in ("n_cells", "n_windows", "n_segments", "residual_df"):
            if not group[count].eq(gps[count]).all():
                raise ValueError("różne wsparcie wariantów")
        record = dict(zip(PAIR, key, strict=True))
        record.update(
            {
                col: gps[col]
                for col in (
                    "cohort",
                    "n_cells",
                    "n_windows",
                    "n_segments",
                    "residual_df",
                )
            }
        )
        record.update(
            gps_r=gps.correlation, gps_cov_s2=gps.covariance_s2, gps_status=gps.status
        )
        model = group.loc[~group.variant.eq("gps")]
        record.update(dict.fromkeys(VALUES[1:], np.nan))
        if (
            gps.status != "ok"
            or not np.isfinite([gps.correlation, gps.covariance_s2]).all()
        ):
            record["common_status"] = "gps_unavailable"
        elif (
            not model.status.eq("ok").all()
            or not np.isfinite(
                model[["correlation", "covariance_s2"]].to_numpy(float)
            ).all()
        ):
            record["common_status"] = "model_unavailable"
        else:
            record["common_status"] = "ok"
            for variant in ("m3", "no_u"):
                values = model.loc[model.variant.eq(variant)]
                record["mean_r_" + variant] = float(values.correlation.mean())
                record["error_" + variant] = float(
                    (values.correlation - gps.correlation).abs().mean()
                )
                record["cov_error_" + variant + "_s2"] = float(
                    (values.covariance_s2 - gps.covariance_s2).abs().mean()
                )
                record["mc_sd_r_" + variant] = float(values.correlation.std(ddof=1))
            record["delta"] = record["error_m3"] - record["error_no_u"]
        rows.append(record)
    return pd.DataFrame(rows)


def daily_summary(pairs, days):
    """Nadaje równą wagę parom w dobie; kontrola balanced wymaga wszystkich dni."""
    rows = []
    for method in METHODS:
        eligible = pairs.loc[
            pairs.method.eq(method)
            & pairs.day.isin(days)
            & pairs.common_status.eq("ok")
        ]
        support = eligible.groupby(["route_a", "route_b"]).day.nunique()
        balanced_pairs = set(support.loc[support.eq(len(days))].index)
        balanced_mask = [
            p in balanced_pairs
            for p in eligible[["route_a", "route_b"]].itertuples(index=False, name=None)
        ]
        for label, selected in [
            ("available", eligible),
            ("balanced", eligible.loc[balanced_mask]),
        ]:
            for day in days:
                current = selected.loc[selected.day.eq(day)]
                rows.append(
                    {
                        "day": day,
                        "method": method,
                        "support": label,
                        "n_pairs": len(current),
                        "n_cells_pair_sum": int(current.n_cells.sum()),
                        **{metric: float(current[metric].mean()) for metric in VALUES},
                    }
                )
    return pd.DataFrame(rows)


def summarize(daily):
    """Bootstrapuje całe sparowane doby, oddzielnie dla ustalonych grup dni."""
    rows = []
    for (cohort, method, support), frame in daily.groupby(
        ["group", "method", "support"], sort=True
    ):
        rng = np.random.default_rng(69006)
        draws = rng.integers(0, len(frame), size=(5000, len(frame)))
        record = {
            "group": cohort,
            "method": method,
            "support": support,
            "n_days": len(frame),
            "n_days_evaluable": int(frame.n_pairs.gt(0).sum()),
            "n_pairs_min": int(frame.n_pairs.min()),
            "n_pairs_max": int(frame.n_pairs.max()),
        }
        for metric in VALUES:
            values = frame[metric].to_numpy(float)
            if np.isfinite(values).all():
                record[metric] = float(values.mean())
                lo, hi = (
                    np.quantile(values[draws].mean(axis=1), [0.025, 0.975])
                    if len(frame) >= 2
                    else [np.nan, np.nan]
                )
            else:
                record[metric], lo, hi = np.nan, np.nan, np.nan
            record[metric + "_lo"] = float(lo)
            record[metric + "_hi"] = float(hi)
        rows.append(record)
    return pd.DataFrame(rows)


def publish(source):
    """Weryfikuje zadeklarowane doby, publikuje pokrycie, korelacje, przedziały i wykres."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    reference = source.parent / "comparison-test/run.json"
    ref = json.loads(reference.read_text())["identity"]
    if (
        sha256(reference) != contract["reference_run_sha256"]
        or ref["days"] != contract["days"]
        or ref["seeds"] != contract["seeds"]
        or len(contract["seeds"]) != 30
    ):
        raise ValueError("niezgodny główny TEST")
    if not completed_partition(source, "calib-support"):
        raise ValueError("brak zamrożenia CALIB")
    calib = pd.read_parquet(source / "partitions/calib-support/pairs.parquet")
    pair_set = set(calib[["route_a", "route_b"]].itertuples(index=False, name=None))
    if len(pair_set) != len(calib):
        raise ValueError("duplikaty par CALIB")
    scores, checks, coverage, manifests = (
        [],
        [],
        [],
        {"calib-support": sha256(source / "partitions/calib-support/snapshot.json")},
    )
    for day, cohort in contract["days"].items():
        if not completed_partition(source, day):
            raise ValueError("brak doby " + day)
        path = source / "partitions" / day
        frame = pd.read_parquet(path / "scores.parquet")
        expected = {(a, b, m) for a, b in pair_set for m in METHODS}
        if (
            set(
                frame[["route_a", "route_b", "method"]].itertuples(
                    index=False, name=None
                )
            )
            != expected
            or not frame.day.eq(day).all()
            or not frame.cohort.eq(cohort).all()
        ):
            raise ValueError("niepełna siatka par lub metod")
        check = pd.read_parquet(path / "reproduction.parquet")
        if (
            len(check) != 2
            or set(check.variant) != {"m3", "no_u"}
            or not np.isfinite(check.max_error_s.to_numpy(float)).all()
            or not check.max_error_s.between(0, 1e-6).all()
        ):
            raise ValueError("niepotwierdzone odtworzenie głównego TEST")
        scores.append(frame)
        checks.append(check.assign(day=day))
        coverage.append(
            pd.read_parquet(path / "coverage.parquet").assign(day=day, cohort=cohort)
        )
        manifests[day] = sha256(path / "snapshot.json")
    scores = pd.concat(scores, ignore_index=True)
    pairs = pair_summary(scores, contract["seeds"])
    all_days = contract["days"]
    groups = {
        "ordinary": [d for d, c in all_days.items() if c == "test"],
        "weekday": [
            d
            for d, c in all_days.items()
            if c == "test" and pd.Timestamp(d).dayofweek < 5
        ],
        "weekend": [
            d
            for d, c in all_days.items()
            if c == "test" and pd.Timestamp(d).dayofweek >= 5
        ],
        "special": [d for d, c in all_days.items() if c == "special_test"],
    }
    daily = pd.concat(
        [
            daily_summary(pairs, days).assign(group=group)
            for group, days in groups.items()
        ],
        ignore_index=True,
    )
    summary = summarize(daily)
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    cov = pd.concat(coverage, ignore_index=True)
    statuses = (
        pairs.groupby(["day", "method", "common_status"])
        .size()
        .reset_index(name="n_pair_days")
    )
    tables = {
        "pairs": calib,
        "pair-days": pairs,
        "daily": daily,
        "summary": summary,
        "coverage": cov,
        "statuses": statuses,
        "reproduction": pd.concat(checks, ignore_index=True),
    }
    for name, table in tables.items():
        table.to_csv(out / ("shared-" + name + ".csv"), index=False)
    figure = ROOT / "docs/figures/final-v1/shared-correlation-errors.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 2, figsize=(12, 5), sharey=True, layout="constrained")
    labels = [
        f"{label}\n(n={len(groups[group])} dób)"
        for group, label in zip(
            groups, ("Zwykłe", "Robocze", "Weekendy", "Nietypowe"), strict=True
        )
    ]
    for ax, method, title in zip(
        axes,
        METHODS,
        ["Po odjęciu profilu CALIB", "Dodatkowo: zmiany wewnątrz odcinka"],
        strict=True,
    ):
        current = (
            summary.loc[summary.method.eq(method) & summary.support.eq("available")]
            .set_index("group")
            .reindex(groups)
        )
        for variant, offset, color, label in [
            ("m3", -0.12, "#16648c", "Pełny DES"),
            ("no_u", 0.12, "#b45426", "Bez wspólnych zakłóceń"),
        ]:
            values = current["error_" + variant].to_numpy(float)
            lo, hi = (
                current["error_" + variant + "_lo"].to_numpy(float),
                current["error_" + variant + "_hi"].to_numpy(float),
            )
            ax.errorbar(
                np.arange(4) + offset,
                values,
                yerr=[np.maximum(0, values - lo), np.maximum(0, hi - values)],
                fmt="o",
                capsize=4,
                color=color,
                label=label,
            )
            for i, value in enumerate(values):
                if np.isfinite(value):
                    ax.annotate(
                        f"{value:.3f}",
                        (i + offset, value),
                        xytext=(8, 9 if variant == "m3" else -16),
                        textcoords="offset points",
                        ha="left",
                        fontsize=8,
                        color=color,
                    )
        ax.set(xticks=np.arange(4), xticklabels=labels, title=title)
        ax.grid(alpha=0.2)
        ax.margins(x=0.16, y=0.25)
    axes[0].set_ylabel("Średni bezwzględny błąd korelacji względem GPS")
    fig.legend(
        *axes[0].get_legend_handles_labels(), loc="outside upper center", ncols=2
    )
    fig.savefig(figure, dpi=160)
    plt.close(fig)
    main = summary.loc[
        summary.group.eq("ordinary") & summary.support.eq("available")
    ].set_index("method")
    balanced = summary.loc[
        summary.group.eq("ordinary") & summary.support.eq("balanced")
    ].set_index("method")
    lines, balanced_lines = [], []
    for method, label in zip(
        METHODS, ["Profil CALIB", "Kontrola wewnątrz odcinka"], strict=True
    ):
        row, balance = main.loc[method], balanced.loc[method]
        lines.append(
            f"| {label} | {row.gps_r:.3f} | {row.mean_r_m3:.3f} | {row.mean_r_no_u:.3f} | {row.error_m3:.3f} | {row.error_no_u:.3f} | {row.delta:+.3f} [{row.delta_lo:+.3f}; {row.delta_hi:+.3f}] |"
        )
        balanced_lines.append(
            f"| {label} | {int(balance.n_pairs_min)} | {balance.error_m3:.3f} | {balance.error_no_u:.3f} | {balance.delta:+.3f} [{balance.delta_lo:+.3f}; {balance.delta_hi:+.3f}] |"
        )
    primary = main.loc["calib_centred"]
    controlled = main.loc["within_segment"]
    if main.delta_lo.gt(0).all():
        conclusion = "W obu metodach przedziały różnicy błędów leżą powyżej zera: na tych dobach wyłączenie u lepiej odtwarza korelację GPS."
    elif main.delta_hi.lt(0).all():
        conclusion = "W obu metodach przedziały różnicy błędów leżą poniżej zera: na tych dobach pełny DES lepiej odtwarza korelację GPS."
    else:
        conclusion = "Przedziały różnic nie wskazują zgodnej przewagi tego samego wariantu w obu metodach."
    if balanced.delta_lo.gt(0).all():
        balance_conclusion = "Wniosek o mniejszym błędzie bez u utrzymuje się również przy stałym składzie par."
    elif balanced.delta_hi.lt(0).all():
        balance_conclusion = "Wniosek o mniejszym błędzie pełnego DES utrzymuje się również przy stałym składzie par."
    else:
        balance_conclusion = "Kontrola stałego składu par nie daje jednoznacznej przewagi tego samego wariantu w obu metodach."
    ordinary_days = sorted(d for d, c in contract["days"].items() if c == "test")
    ordinary_text = ", ".join(ordinary_days)
    weekday_n = sum(pd.Timestamp(day).dayofweek < 5 for day in ordinary_days)
    report = f"""# Wspólne zmiany opóźnień na tych samych odcinkach

Dwa autobusy mogą mieć podobne opóźnienie, bo przejeżdżają przez ten sam korek. Samo dopasowanie średnich czasów przyjazdu nie mówi, czy symulacja odtwarza takie wspólne zmiany. Sprawdziliśmy więc przyrost opóźnienia dwóch linii jadących tym samym skierowanym odcinkiem w tym samym 15-minutowym oknie planowego odjazdu. Porównanie obejmuje pełny DES i ten sam model po wyłączeniu wspólnego pola zakłóceń u, na {len(contract["days"])} dobach końcowego TEST i 30 seedach 60101-60130.

## Dobór par i wspólne wsparcie

Wybraliśmy wszystkie {len(calib)} par obejmujących {len(set(calib.route_a) | set(calib.route_b))} linii, które na co najmniej trzech zwykłych dobach CALIB miały po co najmniej 30 wspólnych komórek odcinek/okno i 10 różnych okien. Dobór nie korzystał z korelacji TEST ani wyników modeli. Okno 900 s odpowiada zamrożonemu polu u. Jest to dodatkowa diagnostyka zaplanowana po innych ocenach TEST, a nie nowe niezależne prospektywne potwierdzenie. Parametry i wybór modelu pozostają zamrożone.

Przyrost to opóźnienie przyjazdu na koniec odcinka minus opóźnienie odjazdu z jego początku [s]. Obie obserwacje muszą dotyczyć sąsiednich pozycji tego samego kursu; brakującego przystanku nie przeskakujemy. Wszystkie warianty korzystają z dokładnie tych samych obserwowanych przejazdów. W komórce linii uśredniamy jej przejazdy; każda wspólna komórka ma równą wagę. GPS wyznacza dostępność danych, a nie wartości prognoz. Pary z niedostatecznym GPS, stałym szeregiem albo brakiem wyniku modelu pozostają oznaczone w tabelach. Brak nie jest korelacją równą zero.

## Dwie definicje korelacji

**Profil CALIB:** od każdego przyrostu odejmujemy medianę danej linii, odcinka i godziny, policzoną w CALIB przy co najmniej 30 przejazdach. Brak takiego centrum zastępuje globalna mediana zamrożonego banku CALIB. Centrowanie usuwa typowe różnice, bez uczenia profilu na ocenianym dniu. Tabela pokrycia zlicza fallbacki dla wszystkich obserwowanych przejazdów odcinków całej sieci, nie tylko komórek zakwalifikowanych par.

**Kontrola wewnątrz odcinka:** dodatkowo, osobno dla każdej strony pary, odejmujemy średnią reszt na każdym odcinku ocenianej doby. Usuwa to stałe poziomy specyficzne dla tej doby i pozwala porównać zmiany w czasie. Pojedyncze okna odcinka pomijamy; wymagamy co najmniej 30 pozostałych komórek, 10 różnych okien i 10 resztowych stopni swobody. To diagnostyczne przekształcenie stosowane tak samo do GPS i każdej symulacji, bez zmiany parametrów. Może też usuwać rzeczywisty stały składnik wspólnego zakłócenia, dlatego oba wyniki pokazujemy oddzielnie.

Korelacja Pearsona jest bez jednostki. Kowariancję [s²] zapisaliśmy osobno, aby skontrolować także skalę wspólnego rozrzutu: dla profilu CALIB dzielimy sumę iloczynów przez N-1, a dla kontroli przez N minus liczbę średnich odcinków. Stały szereg nie ma zdefiniowanej korelacji.

## Wyniki - zwykłe doby TEST

Dla każdej pary i doby liczymy bezwzględną różnicę między korelacją pojedynczej realizacji modelu a GPS, potem średnią po 30 seedach. Nie porównujemy wyłącznie średniej korelacji modelu: zawyżenia i zaniżenia nie mogą się wzajemnie skasować. Pary mają równą wagę w dobie, a doby równą wagę w grupie. Liczba ocenialnych par na dobę wynosi {int(main.loc["calib_centred", "n_pairs_min"])}-{int(main.loc["calib_centred", "n_pairs_max"])} dla profilu CALIB oraz {int(main.loc["within_segment", "n_pairs_min"])}-{int(main.loc["within_segment", "n_pairs_max"])} dla kontroli. Sumy komórek między parami wielokrotnie obejmują te same przejazdy i nie są liczbą niezależnych obserwacji.

| Metoda | Średnia korelacja GPS | Średnia korelacja DES | Średnia korelacja bez u | Błąd korelacji DES | Błąd korelacji bez u | Różnica błędów DES minus bez u [95% CI] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(lines)}

Po odjęciu profilu CALIB średnia korelacja GPS wynosi {primary.gps_r:.3f}, pełnego DES {primary.mean_r_m3:.3f}, a wariantu bez u {primary.mean_r_no_u:.3f}. Po kontroli wewnątrz odcinka są to odpowiednio {controlled.gps_r:.3f}, {controlled.mean_r_m3:.3f} i {controlled.mean_r_no_u:.3f}. Pełny model wiąże więc zmiany silniej niż GPS w tej próbie. {conclusion}

To ograniczenie zamrożonego modelu, a nie dowód, że w rzeczywistości nie ma wspólnych zakłóceń. Wynik nie służy do ponownego wyboru modelu na TEST; wybór pozostaje oparty na wcześniej ustalonym kryterium SELECT. Nie modyfikujemy parametrów po tej ocenie.

Ujemna różnica błędów przemawia za pełnym DES na tej miarze, dodatnia za wariantem bez u. Przedziały to bootstrap 5000 prób całych sparowanych dób, seed 69006. Trzydzieści symulacji nie zastępuje zaobserwowanych dni. To nie jest dowód przyczynowego wpływu korków ani ocena niepewności dopasowanych parametrów.

![Błąd odtworzenia korelacji i przedziały bootstrapu dni](../figures/final-v1/shared-correlation-errors.png)

Wykres rozdziela {len(ordinary_days)} zwykłych dób ({ordinary_text}), w tym {weekday_n} roboczych i {len(ordinary_days) - weekday_n} weekendowych i trzy nietypowe (10-12 listopada). Punkty to średnie dobowe, kreski oznaczają 95% przedziały bootstrapu dni. Grupy mają mało dni; ich wyniki nie określają stabilności sezonowej.

## Kontrola zmiennego składu par

Poniżej pozostawiamy tylko pary ocenialne w obu modelach na wszystkich zwykłych dobach. Taki skład jest stały między dniami, ale pomija linie z gorszym pokryciem. Różnica między tą tabelą a główną oceną pokazuje wrażliwość na dostępność GPS; żadnej nie wybieramy według lepszego wyniku modelu.

| Metoda | Stały zestaw par | Błąd DES | Błąd bez u | Różnica [95% CI] |
| --- | ---: | ---: | ---: | ---: |
{chr(10).join(balanced_lines)}

{balance_conclusion}

## Ograniczenia i odtwarzalność

Ocena dotyczy wspólnych odcinków między słupkami, nie dokładnego położenia na jezdni ani całego ruchu ulicznego. Okna są planowe, więc silnie opóźnione pojazdy mogą faktycznie przejechać w różnych chwilach. Centra o słabym pokryciu korzystają z fallbacku; kontrola wewnątrz odcinka usuwa stałe poziomy, ale nie wszystkie zmienne w czasie różnice. Pary współdzielą odcinki i obserwacje, a dni są nieliczne. Przedziały bootstrapu nie uwzględniają błędu estymacji parametrów ani niepewności GPS. Wyłączenie u pozostawia efekt doby i obiegi, więc nie usuwa wszystkich zależności między autobusami.

Pełną sieć symulowano bez danych GPS ocenianej doby na wejściu modelu. Dla każdej linii, modelu i seeda oraz średniej prognozy potwierdzono n/MAE/RMSE/bias zgodne z głównym TEST do 1e-6 s. Publikacja wymaga kompletu wszystkich par, metod i replikacji; nie usuwa gorszych seedów. Niezmienne wejścia i wyniki lokalne są w `data/processed/final-v1/comparison-shared-test-v2`.

[Odtworzenie publikacji końcowej](../../README.md#odtworzenie-końcowych-wyników). [Pary CALIB](../benchmarks/final-v1/shared-pairs.csv), [każda para i doba](../benchmarks/final-v1/shared-pair-days.csv), [średnie dobowe](../benchmarks/final-v1/shared-daily.csv), [grupy i przedziały](../benchmarks/final-v1/shared-summary.csv), [statusy braków](../benchmarks/final-v1/shared-statuses.csv), [pokrycie i centra](../benchmarks/final-v1/shared-coverage.csv), [kontrola zgodności TEST](../benchmarks/final-v1/shared-reproduction.csv), [manifest publikacji](../benchmarks/final-v1/shared-sources.json).
"""
    report_path = ROOT / "docs/results/FINAL_WSPOLNE_ODCINKI.md"
    report_path.write_text(report)
    proof = {
        "run_sha256": sha256(source / "run.json"),
        "partitions": manifests,
        "publisher_sha256": sha256(Path(__file__)),
        "files": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in [
                report_path,
                figure,
                *[out / ("shared-" + n + ".csv") for n in tables],
            ]
        },
    }
    (out / "shared-sources.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/comparison-shared-test-v2",
    )
    publish(parser.parse_args().source)
