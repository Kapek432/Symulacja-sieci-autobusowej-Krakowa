"""Odtwarzalny audyt pokrycia statusem 1, odstępów i postojów (#21)."""

import argparse
import json
import logging
import subprocess
import tempfile
from datetime import UTC, datetime
from importlib.metadata import version
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from matplotlib.figure import Figure

from krakbus.calib.leave_line_out import check_schedule
from krakbus.calib.snapshot import sha256
from krakbus.config import DEFAULT_CONFIG, ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.ingest.raw import list_partitions, window_dates
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.observed.headway_coverage import (
    coverage_visits,
    observed_gaps,
    summarize_coverage,
)
from krakbus.observed.store import day_path, load_days
from krakbus.sim.network import build_network

logger = logging.getLogger(__name__)
REPORT_COLS = [
    "vehicle_id",
    "trip_id",
    "current_stop_sequence",
    "veh_ts",
    "current_status",
]


def choose_days(registry: pd.DataFrame, days: list[str] | None = None) -> list[str]:
    """Wybiera pełne dni robocze i odrzuca niedostępne jawne żądania.

    Args:
        registry: Rejestr z `service_date` ISO i `status`; jeden rekord na dzień.
        days: Jawne daty do zbadania; None oznacza wszystkie pełne dni robocze.

    Returns:
        Niepusta, posortowana lista unikalnych dat.

    Raises:
        ValueError: Powtórzone daty rejestru, brak dni lub jawna data nie spełnia
            kryteriów `complete` i poniedziałek-piątek.
    """
    if registry.service_date.duplicated().any():
        raise ValueError("powtórzone dni rejestru")
    eligible = registry.loc[
        registry.status.eq("complete")
        & pd.to_datetime(registry.service_date).dt.dayofweek.lt(5),
        "service_date",
    ]
    chosen = sorted(set(eligible if days is None else days))
    if not chosen or set(chosen) - set(eligible):
        raise ValueError("wymagane dostępne pełne dni robocze")
    return chosen


def read_reports(
    paths: list[Path], start: float, end: float
) -> tuple[pd.DataFrame, dict]:
    """Czyta raporty po pliku i usuwa powtórzenia także na granicach plików.

    Args:
        paths: Ścieżki partycji Parquet w deterministycznej kolejności odczytu.
        start: Włączony początek okna `veh_ts`, sekundy epoki UTC.
        end: Wyłączony koniec okna `veh_ts`, sekundy epoki UTC.

    Returns:
        Raporty REPORT_COLS unikalne po pojeździe i czasie, oraz liczniki wejść,
        braków, raportów poza oknem i duplikatów wewnątrz okna. Brak tożsamości,
        czasu, numeru przystanku lub statusu wyklucza raport; statusy 0 i 2
        pozostają w mianowniku. Pierwszy kompletny zapis duplikatu wygrywa.
    """
    counts = {
        "input_rows": 0,
        "invalid_reports": 0,
        "outside_window": 0,
        "duplicate_reports": 0,
    }
    frames = []
    for path in paths:
        raw = pd.read_parquet(path, columns=REPORT_COLS)
        counts["input_rows"] += len(raw)
        d = raw.dropna(subset=REPORT_COLS)
        counts["invalid_reports"] += len(raw) - len(d)
        inside = d.veh_ts.ge(start) & d.veh_ts.lt(end)
        counts["outside_window"] += int((~inside).sum())
        d = d.loc[inside]
        unique = d.drop_duplicates(["vehicle_id", "veh_ts"])
        counts["duplicate_reports"] += len(d) - len(unique)
        if not unique.empty:
            frames.append(unique)
    all_reports = (
        pd.concat(frames, ignore_index=True)
        if frames
        else pd.DataFrame(columns=REPORT_COLS)
    )
    unique = all_reports.drop_duplicates(["vehicle_id", "veh_ts"])
    counts["duplicate_reports"] += len(all_reports) - len(unique)
    counts["unique_reports"] = len(unique)
    return unique.reset_index(drop=True), counts


def _json_records(frame: pd.DataFrame) -> list[dict]:
    # pandas zamienia NaN i nullable na null, zgodny ze ścisłym JSON.
    return json.loads(frame.to_json(orient="records", double_precision=15))


def _gap_counts(gaps: pd.DataFrame) -> dict:
    return {
        "n_observed_gaps": len(gaps),
        "n_gaps_skipping_visits": int(gaps.skipped_planned_visits.gt(0).sum()),
        "n_gaps_reordered": int(gaps.skipped_planned_visits.isna().sum()),
        "n_simultaneous_gaps": int(gaps.observed_headway_s.eq(0).sum()),
    }


def _code_hashes() -> dict[str, str]:
    paths = [
        *sorted((ROOT / "src").rglob("*.py")),
        ROOT / "pyproject.toml",
        ROOT / "uv.lock",
    ]
    return {str(p.relative_to(ROOT)): sha256(p) for p in paths}


def _figures(visits: pd.DataFrame, gaps: pd.DataFrame, bins: list[int], output: Path):
    days = sorted(visits.service_date.unique())
    caption = f"GTFS / VehiclePositions | {days[0]} - {days[-1]} | pełne dni robocze: {len(days)}"
    eligible = visits.loc[visits.pair_eligible]
    by_bin = summarize_coverage(eligible, ["headway_bin"]).dropna(
        subset=["headway_bin"]
    )
    labels = [f"{a}-{b}" for a, b in pairwise(bins)]
    by_bin = by_bin.set_index("headway_bin").reindex(labels)
    x = np.arange(len(labels))
    fig = Figure(figsize=(11, 6), layout="constrained")
    ax = fig.subplots()
    ax.plot(x, by_bin.pair_coverage, "o-", label="Dwa dobre przyjazdy / pary planowe")
    ax.plot(x, by_bin.status1_share, "s-", label="Status 1 / wszystkie raporty wizyt")
    for i, row in enumerate(by_bin.itertuples()):
        if pd.notna(row.n_pairs):
            ax.annotate(
                f"n={int(row.n_pairs)}",
                (i, row.pair_coverage),
                xytext=(0, 8),
                textcoords="offset points",
                ha="center",
                fontsize=8,
            )
    ax.set(
        xticks=x,
        xticklabels=labels,
        xlabel="Planowy odstęp [s], koszyki [od, do)",
        ylabel="Udział",
        ylim=(0, 1.12),
        title="Pokrycie pomiarów a odstęp z rozkładu",
    )
    ax.legend(loc="lower left")
    ax.grid(alpha=0.2)
    fig.suptitle(caption, fontsize=9)
    fig.savefig(output / "coverage_by_headway.png", dpi=150)

    fig = Figure(figsize=(10, 6), layout="constrained")
    ax = fig.subplots()
    for mask, label in [
        (gaps.skipped_planned_visits.eq(0), "Bez pominiętych wizyt planowych"),
        (gaps.skipped_planned_visits.gt(0), "Z pominiętymi wizytami planowymi"),
    ]:
        values = np.sort(gaps.loc[mask, "observed_headway_s"].to_numpy()) / 60
        if len(values):
            ax.step(
                values,
                np.arange(1, len(values) + 1) / len(values),
                where="post",
                label=f"{label}, n={len(values)}",
            )
    ax.set(
        xlabel="Odstęp dostępnych przyjazdów [min]",
        ylabel="Dystrybuanta empiryczna",
        title="Brak obserwacji może sklejać sąsiednie odstępy",
        ylim=(0, 1.02),
    )
    ax.set_xscale("symlog", linthresh=1)
    ax.set_xlim(left=0)
    if ax.lines:
        ax.legend()
    else:
        ax.text(
            0.5, 0.5, "Brak par dobrych obserwacji", transform=ax.transAxes, ha="center"
        )
    ax.grid(alpha=0.2)
    fig.suptitle(caption, fontsize=9)
    fig.savefig(output / "observed_gaps.png", dpi=150)

    fig = Figure(figsize=(11, 6), layout="constrained")
    ax, coverage = fig.subplots(), None
    ax.plot(x, by_bin.median_dwell_s, "o-", color="tab:blue", label="Mediana postoju")
    ax.set(
        xticks=x,
        xticklabels=labels,
        xlabel="Planowy odstęp [s], koszyki [od, do)",
        ylabel="Postój z dwóch dobrych granic [s]",
        title="Postój jest dostępny tylko dla wybranych obserwacji",
    )
    coverage = ax.twinx()
    coverage.plot(
        x, by_bin.dwell_coverage, "s--", color="tab:orange", label="Pokrycie postojów"
    )
    coverage.set(ylabel="Dwa dobre końce postoju / wizyty", ylim=(0, 1))
    ax.legend(loc="lower left")
    coverage.legend(loc="upper right")
    ax.grid(alpha=0.2)
    fig.suptitle(caption, fontsize=9)
    fig.savefig(output / "dwell_by_headway.png", dpi=150)


def run_audit(
    config_path: Path,
    output: Path,
    days: list[str] | None = None,
    routes: list[str] | None = None,
) -> dict:
    """Publikuje audyt na pełnych lokalnych dniach, bez modyfikowania wejść.

    Args:
        config_path: YAML projektu z sekcjami danych i `headway_coverage`.
        output: Nowy katalog na tabele Parquet/CSV, trzy PNG i manifest JSON.
        days: Daty ISO; None wybiera wszystkie pełne dni robocze rejestru.
        routes: Linie GTFS; None oznacza wszystkie aktywne linie każdego dnia.

    Returns:
        Manifest z sumami SHA-256 wejść, kodu i wyjść, zasadami analizy,
        licznikami dnia oraz podsumowaniem. Braki statystyk są JSON null.

    Raises:
        FileExistsError: Katalog wyjściowy już istnieje.
        FileNotFoundError: Brakuje rejestru, manifestu, GTFS, zdarzeń lub raportów.
        ValueError: Niepoprawne dni lub progi, zdarzenia niezgodne z dniem lub
            aktywnym GTFS albo brak wybranych linii w dniach analizy.
    """
    if output.exists():
        raise FileExistsError(f"wybierz nowy katalog wyników: {output}")
    cfg = load_config(config_path)
    settings = yaml.safe_load(config_path.read_text())["headway_coverage"]
    registry = load_days(cfg.data.processed_dir)
    selected = choose_days(registry, days)
    parts = list_partitions(cfg.data.raw_dir / "vehicle_positions")
    inputs = {
        config_path,
        cfg.data.processed_dir / "days.csv",
        cfg.data.processed_dir / "manifest.json",
    }
    inputs.update(sorted((cfg.data.raw_dir / "static").glob("GTFS_KRK_A_*.zip")))
    raw_paths = {}
    for day in selected:
        inputs.add(day_path(cfg.data.processed_dir, day))
        if day not in parts:
            raise FileNotFoundError(f"brak surowych raportów dnia {day}")
        raw_paths[day] = [p for date in window_dates(day) for p in parts.get(date, [])]
        inputs.update(raw_paths[day])
    hashes = {str(p): sha256(p) for p in sorted(inputs)}
    code = _code_hashes()
    idx = index_schedule(load_schedule(cfg.data.raw_dir / "static"))
    all_visits, all_gaps, diagnostics = [], [], {}
    for day in selected:
        logger.info("Analiza pokrycia %s", day)
        net = build_network(idx, day, cfg.data.timezone)
        day_plan = net.stop_times.merge(
            net.trips[["route_id", "direction_id"]], left_on="trip_id", right_index=True
        ).assign(service_date=day)
        plan = (
            day_plan if routes is None else day_plan.loc[day_plan.route_id.isin(routes)]
        )
        if plan.empty:
            diagnostics[day] = {"no_selected_routes": True}
            continue
        ev = pd.read_parquet(day_path(cfg.data.processed_dir, day))
        if set(ev.service_date.dropna()) - {day}:
            raise ValueError(f"obca data w zdarzeniach {day}")
        # Zapisane opóźnienia odnoszą się do planu użytego przy budowie zdarzeń.
        # Kontrola korzysta z pełnego planu, również przy ograniczeniu raportu do wybranych linii.
        try:
            check_schedule(ev, day_plan)
        except ValueError as error:
            raise ValueError(f"{day}: {error}") from error
        reports, counts = read_reports(
            raw_paths[day],
            net.day_start + settings["start_s"],
            net.day_start + settings["end_s"],
        )
        matching = pd.MultiIndex.from_frame(
            reports[["trip_id", "current_stop_sequence"]]
        ).isin(pd.MultiIndex.from_frame(plan[["trip_id", "stop_sequence"]]))
        counts["reports_matching_selected_plan"] = int(matching.sum())
        counts["reports_outside_selected_plan"] = int((~matching).sum())
        counts["remapped_event_rows"] = int(
            ev.get("trip_remapped", pd.Series(dtype=bool)).sum()
        )
        visits = coverage_visits(plan, ev, reports, day_start=net.day_start, **settings)
        counts["n_planned_visits"] = len(plan)
        counts["n_excluded_visits"] = len(plan) - len(visits)
        diagnostics[day] = counts
        all_visits.append(visits)
        all_gaps.append(observed_gaps(visits))
        logger.info(
            "%s: %d wizyt, %d par, %d par obserwowanych",
            day,
            len(visits),
            int(visits.pair_eligible.sum()),
            int(visits.pair_observed.sum()),
        )
    if not all_visits or sum(map(len, all_visits)) == 0:
        raise ValueError("brak wewnętrznych wizyt wybranych linii w oknie")
    visits = pd.concat(all_visits, ignore_index=True)
    gaps = pd.concat(all_gaps, ignore_index=True)
    dimensions = ["service_date", "route_id", "time_bin_s"]
    tables = {
        "by_day": summarize_coverage(visits, ["service_date"]),
        "by_route_period": summarize_coverage(visits, dimensions),
        "by_scheduled_headway": summarize_coverage(
            visits, dimensions + ["headway_bin"]
        ),
        "by_headway": summarize_coverage(
            visits.loc[visits.pair_eligible], ["headway_bin"]
        ),
    }
    actual = gaps.copy()
    bins = settings["headway_bins_s"]
    actual["headway_bin"] = pd.cut(
        actual.observed_headway_s,
        bins=bins,
        right=False,
        labels=[f"{a}-{b}" for a, b in pairwise(bins)],
    )
    tables["by_actual_headway"] = summarize_coverage(
        actual, dimensions + ["headway_bin"]
    )
    summary = _json_records(
        summarize_coverage(visits.assign(cohort="all"), ["cohort"])
    )[0]
    summary.pop("cohort")
    summary.update(_gap_counts(gaps))
    for day, frame in gaps.groupby("service_date"):
        diagnostics[day].update(_gap_counts(frame))
    manifest = {
        "schema_version": 1,
        "issue": 21,
        "days": selected,
        "routes": None if routes is None else sorted(set(routes)),
        "timezone": cfg.data.timezone,
        "settings": settings,
        "quality": {
            "arrivals": "normalize(obs), arr_good",
            "departures": "normalize(obs), dep_good",
            "visits": "interior, no repeated stop; scheduled window",
            "pairs": "fixed scheduled predecessor, no ties, distinct vehicles",
            "reports": "complete fields; unique vehicle_id/veh_ts; raw window",
            "raw_remapping": "not applied; original trip_id joined to active GTFS",
        },
        "base_commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
        "input_sha256": hashes,
        "code_sha256": code,
        "packages": {
            name: version(name)
            for name in ["pandas", "numpy", "matplotlib", "pyarrow", "pyyaml"]
        },
        "summary": summary,
        "by_day": _json_records(tables["by_day"]),
        "diagnostics": diagnostics,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(
        dir=output.parent, prefix=".headway-coverage-"
    ) as temporary:
        stage = Path(temporary) / "result"
        stage.mkdir()
        visits.to_parquet(stage / "visits.parquet", index=False)
        gaps.to_parquet(stage / "observed_gaps.parquet", index=False)
        for name, table in tables.items():
            table.to_csv(stage / (name + ".csv"), index=False)
        _figures(visits, gaps, bins, stage)
        # Sprawdzamy po obliczeniach, czy ingest nie podmienił źródła w trakcie analizy.
        if any(sha256(Path(p)) != digest for p, digest in hashes.items()):
            raise ValueError("dane wejściowe zmieniły się podczas analizy")
        if _code_hashes() != code:
            raise ValueError("kod lub zależności zmieniły się podczas analizy")
        manifest["output_sha256"] = {p.name: sha256(p) for p in sorted(stage.iterdir())}
        (stage / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        )
        stage.rename(output)
    logger.info("Raport zapisany w %s; podsumowanie: %s", output, summary)
    return manifest


def main(argv: list[str] | None = None) -> None:
    """Uruchamia CLI audytu na pełnych dniach roboczych z lokalnego rejestru.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--days", nargs="+")
    parser.add_argument("--routes", nargs="+")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    setup_logging()
    cfg = load_config(args.config)
    name = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
    output = args.output or cfg.data.processed_dir / "headway_coverage" / name
    run_audit(args.config, output, args.days, args.routes)


if __name__ == "__main__":
    main()
