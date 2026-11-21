"""Publikuje audyt chronologii, przecięcie CALIB i dowody z surowych raportów."""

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
from matplotlib import dates as mdates
from matplotlib import pyplot as plt


def distance_m(lat1, lon1, lat2, lon2):
    """Odległość wielkiego koła [m], wyłącznie do diagnostyki śladu GPS."""
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp, dl = p2 - p1, np.radians(lon2 - lon1)
    h = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 6371000 * 2 * np.arcsin(np.sqrt(np.clip(h, 0, 1)))


def source_evidence(raw, case):
    """Sprawdza istnienie obu źródłowych raportów i cofanie sekwencji kursu."""
    raw = raw.sort_values("veh_ts")
    arrival = raw.loc[
        raw.veh_ts.eq(case.previous_arr_ts)
        & raw.trip_id.eq(case.prev_trip)
        & raw.current_stop_sequence.eq(case.prev_sequence)
        & raw.current_status.eq(1)
    ]
    departure = raw.loc[
        raw.veh_ts.eq(case.next_dep_ts)
        & raw.trip_id.eq(case.trip_id)
        & raw.current_stop_sequence.eq(case.stop_sequence)
        & raw.current_status.eq(1)
    ]
    next_trip = raw.loc[raw.trip_id.eq(case.trip_id)]
    after = raw.loc[raw.veh_ts.gt(case.next_dep_ts)].head(1)
    displacement = np.nan
    if not departure.empty and not after.empty:
        a, b = departure.iloc[0], after.iloc[0]
        displacement = float(distance_m(a.lat, a.lon, b.lat, b.lon))
    return {
        "arrival_report_present": not arrival.empty,
        "departure_report_present": not departure.empty,
        "next_trip_sequence_decreases": int(
            next_trip.current_stop_sequence.diff().lt(0).sum()
        ),
        "next_report_displacement_m": displacement,
        "raw_time_conflicts": int(
            raw.groupby("veh_ts")
            .apply(
                lambda g: len(
                    g[
                        ["trip_id", "current_stop_sequence", "current_status"]
                    ].drop_duplicates()
                ),
                include_groups=False,
            )
            .gt(1)
            .sum()
        ),
    }


def trace_case(root, case):
    """Odczytuje stałe 18 dowodów wybranych według największej sprzeczności, bez fitu."""
    lo, hi = (
        int(min(case.next_dep_ts, case.previous_arr_ts) - 120),
        int(max(case.next_dep_ts, case.previous_arr_ts) + 120),
    )
    dates = pd.date_range(
        pd.to_datetime(lo, unit="s", utc=True).normalize(),
        pd.to_datetime(hi, unit="s", utc=True).normalize(),
        freq="D",
    )
    columns = [
        "fetched_at",
        "vehicle_id",
        "trip_id",
        "veh_ts",
        "current_stop_sequence",
        "current_status",
        "lat",
        "lon",
    ]
    files = []
    for date in dates:
        files.extend(
            sorted(
                (root / "raw-inputs/vehicle_positions" / f"date={date:%Y-%m-%d}").glob(
                    "*.parquet"
                )
            )
        )
    if not files:
        raise ValueError("brak źródłowych raportów")
    raw = pd.read_parquet(
        files,
        columns=columns,
        filters=[
            ("vehicle_id", "==", str(case.vehicle_id)),
            ("veh_ts", ">=", lo),
            ("veh_ts", "<=", hi),
        ],
    )
    raw = raw.sort_values(["veh_ts", "fetched_at"]).drop_duplicates(
        ["veh_ts", "trip_id", "current_stop_sequence", "current_status"]
    )
    return raw, source_evidence(raw, case)


def publish(root, source):
    """Sprawdza 40 dób i zapisuje raport jakości oraz jawną próbę dowodów źródłowych."""
    contract = json.loads((source / "run.json").read_text())["identity"]
    verify_snapshot(root / "raw-inputs")
    if sha256(root / "raw-inputs/snapshot.json") != contract["raw_sha256"]:
        raise ValueError("zmienione źródła raportów GPS")
    frames, bad, manifests = [], [], {}
    for day in contract["days"]:
        if not completed_partition(source, day):
            raise ValueError("brak audytu " + day)
        path = source / "partitions" / day
        frames.append(pd.read_parquet(path / "audit.parquet"))
        bad.append(pd.read_parquet(path / "suspect.parquet"))
        manifests[day] = sha256(path / "snapshot.json")
    if not completed_partition(source, "fit-support"):
        raise ValueError("brak audytu wsparcia CALIB")
    manifests["fit-support"] = sha256(source / "partitions/fit-support/snapshot.json")
    daily = pd.concat(frames, ignore_index=True)
    suspect = pd.concat(bad, ignore_index=True)
    groups = (
        daily.loc[daily.route_id.eq("__all__")]
        .groupby("cohort")
        .agg(
            n_days=("day", "size"),
            n_pairs=("n_same_vehicle", "sum"),
            n_point_reversed=("n_point_reversed", "sum"),
            n_disjoint=("n_disjoint_intervals", "sum"),
            n_overlap=("n_uncertainty_overlap", "sum"),
        )
        .reset_index()
    )
    groups["reversed_pct"] = 100 * groups.n_point_reversed / groups.n_pairs
    fit = pd.read_parquet(source / "partitions/fit-support/counts.parquet")
    examples = []
    raw_frames = []
    for cohort, part in suspect.groupby("cohort", sort=True):
        for _, case in (
            part.sort_values(["actual_gap_s", "service_date", "trip_id"])
            .head(3)
            .iterrows()
        ):
            raw, proof = trace_case(root, case)
            examples.append(
                {
                    "cohort": cohort,
                    "day": case.service_date,
                    "route_id": case.route_id,
                    "gap_s": case.actual_gap_s,
                    "interval_gap_s": case.interval_gap_s,
                    "previous_remapped": bool(case.previous_remapped),
                    "next_remapped": bool(case.next_remapped),
                    **proof,
                }
            )
            raw_frames.append((case, raw))
    examples = pd.DataFrame(examples)
    if (
        not examples.arrival_report_present.all()
        or not examples.departure_report_present.all()
    ):
        raise ValueError("brak raportów dowodowych")
    out = ROOT / "docs/benchmarks/final-v1"
    out.mkdir(parents=True, exist_ok=True)
    tables = {
        "cohorts": groups,
        "daily": daily,
        "fit-support": fit,
        "source-examples": examples,
    }
    for name, frame in tables.items():
        frame.to_csv(out / ("chronology-" + name + ".csv"), index=False)
    # Największy przypadek TEST, wybrany z góry według luki, nie wyniku modelu.
    case, raw = min(
        (v for v in raw_frames if v[0].cohort in {"test", "special_test"}),
        key=lambda v: v[0].actual_gap_s,
    )
    figure = ROOT / "docs/figures/final-v1/gps-source-chronology.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True, layout="constrained")
    time = pd.to_datetime(raw.veh_ts, unit="s", utc=True).dt.tz_convert("Europe/Warsaw")
    for trip, color, label in [
        (case.prev_trip, "#146d87", "Poprzedni kurs"),
        (case.trip_id, "#d16b22", "Następny kurs"),
    ]:
        mask = raw.trip_id.eq(trip)
        axes[0].scatter(
            time.loc[mask],
            raw.loc[mask, "current_stop_sequence"],
            s=15,
            color=color,
            label=label,
        )
    anchor = raw.loc[
        raw.veh_ts.eq(case.next_dep_ts) & raw.trip_id.eq(case.trip_id)
    ].iloc[0]
    distances = distance_m(
        anchor.lat, anchor.lon, raw.lat.to_numpy(float), raw.lon.to_numpy(float)
    )
    axes[1].plot(time, distances, color="#146d87", lw=1)
    for ax in axes:
        ax.axvline(
            pd.to_datetime(case.next_dep_ts, unit="s", utc=True).tz_convert(
                "Europe/Warsaw"
            ),
            color="#d16b22",
            ls="--",
            label="Wyznaczony odjazd następcy",
        )
        ax.axvline(
            pd.to_datetime(case.previous_arr_ts, unit="s", utc=True).tz_convert(
                "Europe/Warsaw"
            ),
            color="black",
            ls=":",
            label="Wyznaczony przyjazd poprzednika",
        )
        ax.grid(alpha=0.2)
    axes[0].set_ylabel("Numer przystanku w raporcie")
    axes[1].set_ylabel("Odległość od pozycji odjazdu [m]")
    axes[1].set_xlabel("Czas lokalny [HH:MM], 13.11.2026")
    axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%H:%M", tz="Europe/Warsaw"))
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside upper center", ncols=2, fontsize=9)
    fig.savefig(figure, dpi=160)
    plt.close(fig)
    lines = []
    for row in groups.itertuples():
        lines.append(
            f"| {row.cohort} | {row.n_days} | {row.n_pairs} | {row.n_point_reversed} | {row.n_disjoint} | {row.n_overlap} | {row.reversed_pct:.2f}% |"
        )
    total = fit.loc[fit.scope.eq("all_saved_support")].iloc[0]
    n_decreasing = int(examples.next_trip_sequence_decreases.gt(0).sum())
    n_stationary = int(examples.next_report_displacement_m.le(5).sum())
    n_conflicting = int(examples.raw_time_conflicts.gt(0).sum())
    report = f"""# Audyt chronologii GPS i wpływu na kalibrację

Sprawdziliśmy wszystkie {len(contract["days"])} przyjęte doby CALIB, SELECT i TEST, razem z osobnymi dobami nietypowymi. Celem było ustalenie, czy odwrócona kolejność końca i początku kolejnych kursów wynika z obliczeń czasu, niepewności pomiaru czy oznaczeń dostawcy GPS. Nie zmienialiśmy zamrożonych danych ani parametrów modelu.

## Skala problemu

Punktowy odstęp to planowana przerwa + opóźnienie odjazdu następcy - opóźnienie przyjazdu poprzednika. Dla każdej pary potwierdziliśmy dokładną zgodność tego wyniku z różnicą źródłowych czasów epizodów GPS. Nie wystąpił błąd arytmetyki ani przesunięcie strefy czasowej w tej różnicy.

Przyjazd jest przybliżony pierwszym raportem postoju, a odjazd ostatnim. Moment przyjazdu może leżeć między poprzednim raportem i pierwszym raportem postoju, a odjazdu między ostatnim raportem postoju i kolejnym raportem. Dlatego niewielkie ujemne odstępy mogą mieścić się w tych przedziałach. Przedziały są rozłączne, jeśli nawet najpóźniejszy możliwy odjazd poprzedza najwcześniejszy przyjazd; to silniejsza sprzeczność niż sama ujemna różnica punktowa.

| Kohorta | Doby | Pary tego samego pojazdu | Odwrócenia punktowe | Rozłączne przedziały | Przedziały nakładają się | Odwrócenia [%] |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(lines)}

`calib` oznacza 19 zwykłych dni treningowych, `selection` dziewięć zwykłych dni wyboru, `test` {sum(c == "test" for c in contract["days"].values())} zwykłych dni oceny. Doby `special_*` są osobne. Nie łączymy ich automatycznie z treningiem ani głównym testem.

## Co pokazują raporty źródłowe

Wybraliśmy po trzy największe odwrócenia z każdej z sześciu kohort, łącznie 18 przypadków. Dobór według luki służy diagnozie skrajności; nie jest losową próbą i nie określa częstości mechanizmów w całym zbiorze. W każdym z nich oba znaczniki epizodów występują dosłownie w surowych VehiclePositions dla odpowiedniego pojazdu, kursu, przystanku i statusu postoju.

W {n_decreasing} z 18 prób numer przystanku następnego kursu cofa się w kolejnych raportach. W {n_stationary} przypadkach raport bezpośrednio po wyznaczonym odjeździe znajduje się najwyżej 5 m od jego pozycji. W {n_conflicting} próbach dla tego samego czasu pojazdu występują różne stany kursu lub przystanku; samo usuwanie duplikatów nie rozstrzyga, który opis jest prawidłowy. Krótki odstęp do następnego raportu potwierdza gęstość raportowania, ale sam nie potwierdza fizycznego odjazdu autobusu. Etykiety kursów/statusów mogą zmieniać się podczas pobytu na terminalu; obecna rekonstrukcja granicy epizodu nie rozpoznaje wszystkich takich sytuacji.

![Źródłowe numery przystanków i pozycja pojazdu w największym odwróceniu TEST](../figures/final-v1/gps-source-chronology.png)

Przykład dotyczy linii {case.route_id}, {case.service_date}. Różnica punktowa wynosi {case.actual_gap_s:.0f} s. Dostawca oznacza początek kolejnego kursu, później wraca do końca poprzedniego. Na wykresie są surowe stany raportów, nie prognozy DES. Samo sortowanie zdarzeń lub podmiana strefy czasowej nie naprawi tej sprzeczności. Nie ustaliliśmy jednej przyczyny dostawcy dla wszystkich odwróceń.

## Czy problem dotyczył kalibracji

Tak. W faktycznie zapisanym wsparciu CALIB jest {int(total.n_support_loops)} par. {int(total.n_point_reversed)} ma odwrócone czasy punktowe, a {int(total.n_disjoint_intervals)} rozłączne przedziały niepewności. To odpowiednio {100 * total.n_point_reversed / total.n_support_loops:.2f}% i {100 * total.n_disjoint_intervals / total.n_support_loops:.2f}% zapisanych par. Tabela linii wskazuje przecięcia z tym wsparciem; nie każda para trafia do każdego fitu, ponieważ lokalne konteksty ograniczają oba kursy do wybranych linii.

Nie możemy na tej podstawie twierdzić, że parametry byłyby identyczne po usunięciu tych przypadków. Mały odsetek nie jest dowodem braku wpływu na optimum. Wyniki końcowe nadal odnoszą się do jawnie zamrożonej rekonstrukcji GPS. Dodatkowa ocena porówna te same zamrożone modele na pełnej próbie, bez podejrzanych przyjazdów końcowych oraz bez obu kursów podejrzanej pary. Jest to kontrola wrażliwości oceny, nie ponowna kalibracja ani nowy niezależny TEST.

Przebudowa rekonstrukcji wymagałaby określenia i sprawdzenia reguł fizycznego przyjazdu/odjazdu na CALIB, nowej wersji zdarzeń i ponownego fitu oraz osobnego oznaczenia ponownej oceny. Nie usuwamy wybranych przypadków po cichu z istniejących wyników. W sprawozdaniu GPS opisujemy jako rekonstrukcję zdarzeń z raportów, z audytem jakości, a nie bezbłędną prawdę odniesienia.

## Odtwarzalność

Wejścia, partycje dobowe i zapisane wsparcie CALIB mają manifesty SHA. Identyfikatory kursów i surowe raporty pozostają lokalnie; w repo są agregaty i anonimowe przypadki opisane datą oraz linią. Polecenia: `uv run python tools/calibration/audit_final_chronology.py` oraz `uv run python tools/reports/publish_final_chronology_audit.py`.

[Kohorty](../benchmarks/final-v1/chronology-cohorts.csv), [doby i linie](../benchmarks/final-v1/chronology-daily.csv), [przecięcie wsparcia CALIB](../benchmarks/final-v1/chronology-fit-support.csv), [18 przykładów źródłowych](../benchmarks/final-v1/chronology-source-examples.csv), [manifest publikacji](../benchmarks/final-v1/chronology-sources.json).
"""
    target = ROOT / "docs/results/FINAL_AUDYT_CHRONOLOGII.md"
    target.write_text(report)
    proof = {
        "audit_run_sha256": sha256(source / "run.json"),
        "partitions": manifests,
        "publisher_sha256": sha256(Path(__file__)),
        "files": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in [
                target,
                figure,
                *[out / ("chronology-" + n + ".csv") for n in tables],
            ]
        },
    }
    (out / "chronology-sources.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    args = parser.parse_args()
    publish(args.root, args.root / "chronology-audit-v1")
