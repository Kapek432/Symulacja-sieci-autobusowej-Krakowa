"""Publikuje końcowy audyt liczników, flag postoju i czasów na wspólnych kursach."""

import argparse
import json
from pathlib import Path

import matplotlib
import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT

matplotlib.use("Agg")
from matplotlib import dates as mdates
from matplotlib import pyplot as plt


def publish(source):
    """Odtwarza tabelę i figurę wyłącznie ze zweryfikowanego pomiaru końcowej sceny."""
    record = verify_snapshot(source)
    summary = record["metadata"]
    counts = pd.read_parquet(source / "counts.parquet")
    epoch = int(
        pd.Timestamp(
            summary["service_date"] + " 12:00:00", tz="Europe/Warsaw"
        ).timestamp()
    )
    example = counts.loc[counts.t.eq(epoch)].iloc[0]
    minute = counts.loc[counts.t.mod(60).eq(0)].copy()
    local = pd.to_datetime(minute.t, unit="s", utc=True).dt.tz_convert("Europe/Warsaw")
    daytime = minute.loc[local.dt.hour.between(6, 21)]
    differences = {
        field: float((daytime["des_" + field] - daytime["gps_" + field]).mean())
        for field in ["visible", "layover", "run"]
    }
    table = ROOT / "docs/benchmarks/final-v1"
    table.mkdir(parents=True, exist_ok=True)
    counts.to_csv(table / "replay-counts.csv", index=False)
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True, layout="constrained")
    for prefix, color, label in [("gps", "#0072B2", "GPS"), ("des", "#B44100", "DES")]:
        axes[0].plot(local, minute[prefix + "_visible"], label=label, color=color)
        axes[1].plot(
            local,
            minute[prefix + "_run"],
            label=label + " bez flagi postoju",
            color=color,
        )
        axes[1].plot(
            local,
            minute[prefix + "_layover"],
            "--",
            label=label + " z flagą postoju",
            color=color,
        )
    for field, label in [
        ("reported", "Raport w poprzednich 120 s"),
        ("scope", "Zakres linii DES"),
        ("service_day", "Dopasowany plan i doba"),
    ]:
        axes[2].plot(local, minute["gps_" + field + "_120s"], label=label)
    for ax, title in zip(
        axes,
        [
            "Licznik po filtrze terenu/mostu",
            "Flaga przerwy między kursami",
            "Dostępność raportów GPS",
        ],
        strict=True,
    ):
        ax.set_title(title, loc="left")
        ax.set_ylabel("Pojazdy / obiegi")
        ax.set_ylim(bottom=0)
        ax.grid(alpha=0.25)
        ax.legend(ncols=2, fontsize=8)
    axes[-1].set_xlabel("Czas lokalny, 9 listopada 2026 r. i noc następnej daty")
    axes[-1].xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M", tz="Europe/Warsaw")
    )
    figure = ROOT / "docs/figures/final-v1/replay-counts.png"
    figure.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(figure, dpi=170)
    plt.close(fig)
    lines = [
        "# Końcowy audyt liczników GPS i DES",
        "",
        "Sprawdziliśmy scenę miejską dla 9 listopada 2026 r. i seeda 60101, wybranych wcześniej jako pierwszy zwykły dzień roboczy TEST i pierwsza replikacja. Audyt nie ocenia średniej prognozy z 30 powtórzeń. Teren i mosty mają ten sam zamrożony stan pokrycia w całym pomiarze.",
        "",
        f"Pomiar obejmuje {summary['minute_points']} chwil minutowych na pełnej wspólnej osi oraz dodatkowe sekundy wokół ustalonej godziny 12:00, łącznie {len(counts)} chwil. Niezależna rekonstrukcja JSONL zgadza się z VehicleTrack.Sample w Unity, także dla flag postoju. W {summary['unity_fleet_checks']} chwilach potwierdzono rzeczywisty BusFleet.VisibleCount. Paczka GPS zawiera {summary['vehicles']['gps']} identyfikatorów, a DES {summary['vehicles']['des']} obiegi; nie są wspólnymi identyfikatorami pojazdów.",
        "",
        "![Liczniki i skład postojów](../figures/final-v1/replay-counts.png)",
        "",
        "## Przykład o 12:00",
        "",
        "Tabela rozdziela dostępność próbki, odrzucenie pozycji przez teren/most oraz flagę przerwy między kursami. Wszystkie wiersze opisują tę samą sekundę; liczniki nie zależą od kadru.",
        "",
        "| Składnik | GPS | DES |",
        "| --- | ---: | ---: |",
    ]
    for title, field in [
        ("Dostępna próbka przed filtrem terenu", "sample"),
        ("Odrzucone przez teren/most", "terrain"),
        ("Licznik w scenie", "visible"),
        ("Bez flagi przerwy między kursami", "run"),
        ("Z flagą przerwy między kursami", "layover"),
        ("Luka próbek ponad 120 s", "gap"),
        ("Próbka jawnie ukryta", "hidden"),
        ("Poza zakresem trajektorii", "outside"),
    ]:
        lines.append(
            f"| {title} | {int(example['gps_' + field])} | {int(example['des_' + field])} |"
        )
    lines += [
        "",
        f"Różnica licznika wynosi {int(example.des_visible - example.gps_visible)}. W kategorii z flagą przerwy różnica wynosi {int(example.des_layover - example.gps_layover)}, a bez flagi {int(example.des_run - example.gps_run)}. DES rysuje ciągłą przerwę między kursami na tym samym słupku, a GPS nadaje flagę heurystycznie z raportów, pozycji i planu. Kategoria bez flagi obejmuje również postoje na przystankach w trakcie kursu. Nie nazywamy jej liczbą autobusów rzeczywiście jadących.",
        "",
        f"W poprzednich 120 s było {int(example.gps_reported_120s)} ID z raportem veh_ts, z czego {int(example.gps_service_day_120s)} dopasowano do planu i tej doby. Raport z ostatnich 120 s oraz próbka trajektorii w konkretnej sekundzie są różnymi warunkami: interpolacja może wymagać także kolejnej próbki. Różnica tych liczników nie jest automatycznie liczbą utraconych autobusów.",
        "",
        f"W 960 minutach od 06:00 do przed 22:00 średnia różnica DES minus GPS wynosi {differences['visible']:.1f} dla całego licznika, {differences['layover']:.1f} z flagą przerwy i {differences['run']:.1f} bez niej. Są to różnice sposobu reprezentacji ruchu i dostępności pozycji, nie oszacowanie udziału błędu dopasowania.",
        "",
        "## Czasy na tych samych kursach i przystankach",
        "",
        "Odcinek parujemy od odjazdu do przyjazdu na następny planowy przystanek, wymagając dobrych czasów i zgodnego ID pojazdu GPS na obu końcach. Postoje porównujemy tylko wewnątrz kursu, z dobrym przyjazdem i odjazdem oraz nieujemną długością. Klucze z wieloma epizodami GPS są wykluczone. Różnica to DES minus GPS w tej samej parze; osobno podajemy mediany obu prób.",
        "",
        "| Miara | Sparowane / dostępne | Kursy | Mediana GPS [s] | Mediana DES [s] | Mediana różnicy [s] | MAE [s] |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for key, title in [
        ("travel", "Jazda odcinkiem"),
        ("dwell", "Postój w trakcie kursu"),
    ]:
        p = summary["paired_stop_events"][key]
        lines.append(
            f"| {title} | {p['paired']} / {p['eligible']} | {p['trips']} | {p['gps_median_s']:.1f} | {p['des_median_s']:.1f} | {p['signed_median_s']:.1f} | {p['mae_s']:.1f} |"
        )
    pairs = summary["paired_stop_events"]
    lines += [
        "",
        f"Wyłączono {pairs['ambiguous_observed_stop_keys']} kluczy z wieloma epizodami; {pairs['negative_interior_dwell']} dobrych wewnętrznych postojów miało ujemny czas. W tej próbce DES daje dłuższą jazdę i krótsze postoje. Modelowe postoje wewnątrz kursu pochodzą z rozkładu, a GPS odtwarza przedział raportów postoju. Wynik jednej doby i replikacji nie potwierdza całego rozkładu czasów i nie wyjaśnia przyczynowo różnicy liczników.",
        "",
        "## Odtworzenie i ograniczenia",
        "",
        "W Play otwórz BusReplayComparisonCity i poczekaj na gotowość miasta. Uruchom `tools/unity/sample_final_counts.cs` przez polecenie eval_file Unity CLI; skrypt zapisuje nowy CSV i przywraca czas oraz pozycje floty. Następnie `uv run python tools/unity/audit_final_replay.py` i `uv run python tools/reports/publish_final_replay_audit.py`. Gotowy audyt jest niezmienny; ponowienie go weryfikuje. Publikacja wymaga wyłącznie jego zapisanej migawki, bez Unity i źródłowych raportów GPS.",
        "",
        "Audyt odtwarza reguły reprezentacji. Nie ustala rzeczywistej liczby pojazdów w ruchu, odwołanych kursów ani przyczyn brakujących raportów. Przerwy na pętli i wewnętrzne postoje to osobne wielkości. Filtr terenu korzysta ze stanu pokrycia zapisanej mapy, bez zmian kadru/LOD w pomiarze. [Tabela chwil](../benchmarks/final-v1/replay-counts.csv), [podsumowanie i pochodzenie](../benchmarks/final-v1/replay-counts-complete.json).",
        "",
    ]
    report = ROOT / "docs/results/FINAL_AUDYT_LICZNIKOW.md"
    report.write_text("\n".join(lines))
    proof = summary | {
        "audit_snapshot_sha256": sha256(source / "snapshot.json"),
        "producer_sha256": sha256(Path(__file__)),
        "daytime_mean_differences": differences,
        "example": example.to_dict(),
        "report_sha256": sha256(report),
        "figure_sha256": sha256(figure),
    }
    (table / "replay-counts-complete.json").write_text(
        json.dumps(proof, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=ROOT / "data/processed/final-v1/replay-count-audit-v1",
    )
    publish(parser.parse_args().source)
