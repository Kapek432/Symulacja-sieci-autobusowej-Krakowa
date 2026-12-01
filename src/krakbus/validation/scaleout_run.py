"""Wznawialna kolejka kalibracji; procesy używają zarchiwizowanego kodu."""

import argparse
import json
import logging
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.calib.warm_start import accepted_params, choose_warm_start, route_segments
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.validation.artifacts import open_run
from krakbus.validation.queue import (
    Handle,
    available_cpus,
    available_memory_gib,
    parse_route_jobs,
    resolve_route_jobs,
    run_ordered,
)
from krakbus.validation.scaleout import build_registry, coverage, rank_routes

logger = logging.getLogger(__name__)


def pending_batches(corridor, excluded, ranking, accepted):
    """Układa rozłączne partie kalibracji: korytarz, wykluczone linie, ranking.

    Args:
        corridor: Linie korytarza kalibrowane w pierwszej kolejności.
        excluded: Wykluczone linie wymagające osobnej partii kalibracji.
        ranking: Identyfikatory linii w kolejności malejącej liczby zdarzeń calib.
        accepted: Identyfikatory linii z już zaakceptowanym modelem indywidualnym.

    Returns:
        Lista niepustych list linii; zaakceptowane i wcześniej przydzielone linie są
        pomijane.
    """
    seen = set(accepted)
    batches = []
    for routes in [corridor, excluded, *[[r] for r in ranking]]:
        batch = [r for r in routes if r not in seen]
        seen.update(batch)
        if batch:
            batches.append(batch)
    return batches


def freeze_worker(root: Path, output: Path) -> Path:
    """Archiwizuje źródła i konfigurację procesu kalibracyjnego.

    Args:
        root: Katalog główny źródeł lub plików wynikowych.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Katalog zweryfikowanej migawki kodu z dowiązaniem do danych projektu.
    """
    if output.exists():
        verify_snapshot(output)
        return output
    sources = {
        str(p.relative_to(root)): p
        for folder, glob in (("src", "*.py"), ("configs", "*.yaml"))
        for p in (root / folder).rglob(glob)
    }
    result = create_snapshot(
        output.parent, output.name, {"kind": "calibration-worker"}, {}, sources
    )
    (result / "data").symlink_to((root / "data").resolve(), target_is_directory=True)
    return result


def training_frame(snapshot: Path):
    """Odtwarza ramkę rankingową wyłącznie z dni calib migawki.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.

    Returns:
        Obserwacje połączone z linią według klucza zdarzenia, z `partition=calib`.
    """
    metadata = verify_snapshot(snapshot)["metadata"]
    frame = pd.read_parquet(snapshot / "observed.parquet")
    if not frame.service_date.isin(metadata["split"]["calib"]).all():
        raise ValueError("ranking zawiera dzień spoza calib")
    plan = pd.read_parquet(snapshot / "plan.parquet")
    return frame.merge(plan[KEY + ["route_id"]], on=KEY, validate="one_to_one").assign(
        partition="calib"
    )


def append_failures(path: Path, rows: list[dict]) -> None:
    """Dopisuje wiersze nieudanych linii do dziennika JSON Lines.

    Dziennik nigdy nie jest nadpisywany, więc wznowienie i retry nie usuwają
    wcześniejszej diagnozy.

    Args:
        path: Plik `failures.jsonl` uruchomienia.
        rows: Wiersze linii ze statusem `failed` lub `crashed`.
    """
    if not rows:
        return
    with path.open("a") as log:
        for row in rows:
            log.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")


def _published(outcomes: pd.DataFrame) -> pd.Series:
    # Starsze outcomes.csv nie mają kolumny published: wszystkie wiersze były wynikiem.
    if "published" not in outcomes:
        return pd.Series(True, index=outcomes.index)
    return outcomes.published.astype(str).str.lower().eq("true")


def official_outcomes(outcomes: pd.DataFrame) -> pd.DataFrame:
    """Wybiera wiersze, które ustalają status linii w coverage.

    Wynik partii uruchomionej, ale nieopublikowanej (po osiągnięciu celu albo za
    partią z awarią) zależy od liczby jobów, więc nie wpływa na statusy ani retry.
    Awaria procesu pozostaje widoczna jako diagnoza.

    Args:
        outcomes: Wyniki jobów z kolumnami `route_id`, `status` i opcjonalnie
            `published`.

    Returns:
        Wiersze opublikowane oraz wiersze `crashed`.
    """
    return outcomes.loc[_published(outcomes) | outcomes.status.eq("crashed")]


def failed_routes(outcomes: pd.DataFrame) -> list[str]:
    """Wybiera linie, których ostatni opublikowany wynik to `failed`.

    Args:
        outcomes: Wyniki jobów z kolumnami `route_id`, `status` i opcjonalnie
            `published`, w kolejności zapisu.

    Returns:
        Linie do retry w kolejności pierwszego wystąpienia.
    """
    outcomes = outcomes.loc[_published(outcomes)]
    frame = outcomes.assign(route_id=outcomes.route_id.astype(str))
    last = frame.groupby("route_id", sort=False).status.last()
    return [route for route, status in last.items() if status == "failed"]


def next_attempt(output: Path) -> tuple[str, bool]:
    """Wskazuje katalog kolejnego retry albo nieukończony retry do wznowienia.

    Args:
        output: Katalog uruchomienia kolejki z `result.json`, jeżeli istnieją retry.

    Returns:
        Nazwa `retry-NNN` i flaga, czy wznowić istniejący, nieopublikowany retry.
        Ukończenie publikacji określa rejestr wskazany w `result.json`.
    """
    existing = sorted(
        p.name for p in output.glob("retry-[0-9][0-9][0-9]") if p.is_dir()
    )
    if existing:
        result = json.loads((output / "result.json").read_text())
        # Sam rejestr może już istnieć po przerwaniu zapisu CSV lub JSON.
        if Path(result["registry"]).name != existing[-1]:
            return existing[-1], True
    number = int(existing[-1].split("-")[1]) + 1 if existing else 1
    return f"retry-{number:03d}", False


def plan_retry(
    routes: list[str], choose: Callable[[str], dict], attempt: str
) -> tuple[dict, list[dict]]:
    """Ustala warm-starty retry; linia bez źródła warm-startu dostaje `failed`.

    Args:
        routes: Linie do ponowienia.
        choose: Funkcja zwracająca warm-start linii lub zgłaszająca ValueError.
        attempt: Nazwa podejścia `retry-NNN`.

    Returns:
        Warm-starty według linii i wiersze wyników dla linii bez warm-startu.
    """
    warm, rows = {}, []
    for route in routes:
        try:
            warm[route] = choose(route)
        except ValueError as exc:
            rows.append(
                {
                    "route_id": route,
                    "status": "failed",
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                    "attempt": attempt,
                    "published": False,
                }
            )
    return warm, rows


def queue_batches(
    jobs: list[tuple[int, Path, list[str]]],
    route_jobs: int,
    start: Callable[[Path, list[str], bool], Handle],
    accept: Callable[[int, list[dict], list[dict]], bool],
    failures: Path,
    *,
    attempt: str = "batch",
    poll_s: float = 1.0,
) -> list[dict]:
    """Uruchamia partie równolegle i zbiera wyniki linii z diagnozą awarii.

    Partia z istniejącym raportem nie jest liczona ponownie. Linie `failed` z partii
    uruchomionych w tym wywołaniu i linie `crashed` trafiają do `failures.jsonl`.

    Args:
        jobs: Partie jako (numer, katalog, linie) w kolejności publikacji.
        route_jobs: Maksymalna liczba jednocześnie działających partii.
        start: Uruchamia proces partii (katalog, linie, czy wznowić).
        accept: Publikuje udaną partię (numer, wyniki linii, dotychczasowe wiersze
            wyników); False zatrzymuje start kolejnych partii.
        failures: Dziennik `failures.jsonl`.
        attempt: Nazwa podejścia zapisywana w wierszach.
        poll_s: Przerwa między odpytaniami procesów, w sekundach.

    Returns:
        Wiersze wyników linii: najpierw opublikowane, potem pozostałe uruchomione.
    """
    outcomes: list[dict] = []
    ran: set[Path] = set()

    def rows_from_report(job, published):
        number, folder, _ = job
        results = verify_snapshot(folder / "report")["metadata"]["results"]
        rows = [
            {**r, "batch": number, "attempt": attempt, "published": published}
            for r in results
        ]
        if folder in ran:
            append_failures(failures, [r for r in rows if r["status"] == "failed"])
        return results, rows

    def launch(job):
        _, folder, routes = job
        if (folder / "report").exists():
            return None
        ran.add(folder)
        return start(folder, routes, folder.exists())

    def publish(job):
        results, rows = rows_from_report(job, True)
        outcomes.extend(rows)
        return accept(job[0], results, outcomes)

    for result in run_ordered(jobs, route_jobs, launch, publish, poll_s=poll_s):
        if result.published:
            continue
        number, folder, routes = result.job
        if result.returncode != 0:
            rows = [
                {
                    "route_id": route,
                    "status": "crashed",
                    "batch": number,
                    "attempt": attempt,
                    "returncode": result.returncode,
                    "log": str(folder.parent / f"{folder.name}.log"),
                    "published": False,
                }
                for route in routes
            ]
            append_failures(failures, rows)
        else:
            _, rows = rows_from_report(result.job, False)
        outcomes.extend(rows)
    return outcomes


def _launch_batch(command: list[str], worker: Path, log: Path) -> Handle:
    with log.open("a") as stream:
        # Proces potomny dziedziczy deskryptor; rodzic może zamknąć swoją kopię.
        return subprocess.Popen(
            command,
            cwd=worker,
            env={**os.environ, "PYTHONPATH": str(worker / "src")},
            stdout=stream,
            stderr=subprocess.STDOUT,
        )


def _route_jobs(raw: dict, setting) -> int:
    queue = raw["calibration"].get("queue", {})
    jobs, why = resolve_route_jobs(
        setting if setting is not None else queue.get("route_jobs", "auto"),
        batch_workers=raw["calibration"]["batch"]["workers"],
        memory_per_job_gib=queue.get("memory_per_job_gib", 2.0),
        memory_fraction=queue.get("memory_fraction", 0.7),
        cpus=available_cpus(),
        memory_gib=available_memory_gib(),
    )
    logger.info("Równoległe partie: %d (%s)", jobs, why)
    return jobs


def _write_progress(output, training, published, outcomes, route_jobs):
    frame = pd.DataFrame(outcomes).assign(route_jobs=route_jobs)
    atomic_write_bytes(output / "outcomes.csv", frame.to_csv(index=False).encode())
    current = coverage(
        training, published, official_outcomes(frame) if len(frame) else frame
    )
    atomic_write_bytes(output / "coverage.csv", current.to_csv(index=False).encode())
    return current


def _write_result(
    output, published, current, target, blocked_batch=None, retry_attempt=None
):
    summary = {
        # Niepełny wynik po awarii partii: rejestr kończy się przed tą partią.
        "complete": blocked_batch is None and retry_attempt is None,
        "blocked_batch": blocked_batch,
        "registry": str(published.resolve()),
        "coverage": float(current.loc[current.calibrated, "event_share"].sum()),
        "target": target,
        "accepted_routes": current.loc[current.calibrated, "route_id"].tolist(),
    }
    if retry_attempt is not None:
        summary["retry_attempt"] = retry_attempt
    atomic_write_bytes(output / "result.json", json.dumps(summary, indent=2).encode())


def _publish_retry(output, checkpoint):
    verify_snapshot(checkpoint)
    # JSON jest znacznikiem ukończenia: dopiero po nim wolno zacząć kolejne retry.
    # Przerwany zapis odtwarzamy z tej samej niezmiennej migawki, także wielokrotnie.
    for name in ("outcomes.csv", "coverage.csv", "result.json"):
        atomic_write_bytes(output / name, (checkpoint / name).read_bytes())
    return Path(json.loads((checkpoint / "result.json").read_text())["registry"])


def run(
    snapshot: Path,
    output: Path,
    *,
    resume=False,
    route_jobs: int | str | None = None,
    retry_failed=False,
):
    """Kalibruje kolejne partie linii do docelowego pokrycia zdarzeń calib.

    Partie działają równolegle, ale rejestry są publikowane w kolejności partii,
    więc wynik nie zależy od liczby procesów. Awaria procesu partii nie przerywa
    kolejki; jej linie dostają `crashed`, a `--resume` liczy partię ponownie.
    Awaria partii za osiągniętym celem nie zmienia ukończonego wyniku. Retry w toku
    ma `complete: false` i jest wznawiane przez `--resume --retry-failed`, także
    po przerwaniu publikacji CSV i JSON, bez ponownego fitu gotowych raportów.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.
        output: Docelowy katalog artefaktu lub plik wynikowy.
        resume: Czy wznowić istniejące uruchomienie po sprawdzeniu tożsamości wejść.
        route_jobs: Liczba jednoczesnych partii lub `auto`; None bierze
            `calibration.queue.route_jobs` z configu workera.
        retry_failed: Czy jawnie ponowić linie `failed` (wymaga `resume`).

    Returns:
        Ścieżka ostatniego opublikowanego rejestru modeli.

    Raises:
        ValueError: Niepoprawne `route_jobs`; retry bez `--resume` lub ukończonej
            kolejki ani retry w toku; zwykłe wznowienie po rozpoczętym retry.
    """
    if route_jobs is not None:
        route_jobs = parse_route_jobs(route_jobs)
    training = training_frame(snapshot)
    worker = freeze_worker(ROOT, output / "worker")
    config = worker / "configs/config.yaml"
    raw = yaml.safe_load(config.read_text())
    target = raw["validation"]["coverage_target"]
    registry = worker / "configs/calib"
    source_record = verify_snapshot(snapshot)
    # calibration.queue celowo poza tożsamością: to ustawienie maszyny.
    identity = {
        "snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "worker_sha256": sha256(worker / "snapshot.json"),
        "target": target,
        "batch": raw["calibration"]["batch"],
    }
    # Manifest przebiegu zapisujemy osobno względem istniejącego zapisu procesu obliczeń.
    open_run(output / "execution", identity, resume=resume)
    jobs = _route_jobs(raw, route_jobs)

    def start(folder, routes, resume_batch, extra=()):
        command = [
            sys.executable,
            "-m",
            "krakbus.calib.batch",
            "--snapshot",
            str(snapshot.resolve()),
            "--registry",
            str(registry.resolve()),
            "--routes",
            *routes,
            "--output",
            str(folder.resolve()),
            "--config",
            str(config.resolve()),
            *extra,
        ]
        if resume_batch:
            command.append("--resume")
        logger.info("Partia %s, linie %s", folder.name, routes)
        return _launch_batch(command, worker, folder.parent / f"{folder.name}.log")

    if retry_failed:
        result = output / "result.json"
        summary = json.loads(result.read_text()) if result.exists() else {}
        if (
            not resume
            or not result.exists()
            or (not summary.get("complete", True) and not summary.get("retry_attempt"))
        ):
            raise ValueError("retry wymaga --resume i ukończonej kolejki")
        return _retry(snapshot, output, raw, training, target, jobs, start)
    # Zwykłe wznowienie przebudowałoby wynik z samych partii i zgubiło retry.
    if any(output.glob("retry-[0-9][0-9][0-9]")):
        raise ValueError(
            "kolejka ma już retry; użyj --resume --retry-failed albo nowego katalogu"
        )

    ranking = rank_routes(training, target)
    ranking.to_csv(output / "ranking.csv", index=False)
    reusable = (
        ROOT / "data/processed/calib_batch/pilot179-v1/report/route-179/route.yaml"
    )
    published = output / "registries/initial"
    if published.exists():
        verify_snapshot(published)
    else:
        build_registry(registry, [reusable], published)
    initial = verify_snapshot(published)["metadata"]["accepted_routes"]
    corridor = list(map(str, raw["validation"]["routes"]))
    if "608" in source_record["metadata"]["routes"]:
        corridor.append("608")
    batches = pending_batches(
        corridor,
        list(map(str, raw["validation"]["excluded_routes"])),
        ranking.route_id.tolist(),
        initial,
    )
    state = {"published": published, "stopped_at_target": False}

    def accept(number, results, outcomes):
        report = output / f"batch-{number:03d}/report"
        next_registry = output / f"registries/batch-{number:03d}"
        if not next_registry.exists():
            build_registry(
                state["published"],
                [
                    report / f"route-{r['route_id']}/route.yaml"
                    for r in results
                    if r["status"] == "ok"
                ],
                next_registry,
            )
        else:
            verify_snapshot(next_registry)
        state["published"] = next_registry
        current = _write_progress(output, training, next_registry, outcomes, jobs)
        share = current.loc[current.calibrated, "event_share"].sum()
        logger.info("Coverage %.3f, rejestr %s", share, next_registry)
        # Oba początkowe partie (numery 2 i 3) zawsze przed zatrzymaniem po celu.
        state["stopped_at_target"] = number >= 3 and share >= target
        return not state["stopped_at_target"]

    outcomes = queue_batches(
        [
            (index + 2, output / f"batch-{index + 2:03d}", routes)
            for index, routes in enumerate(batches)
        ],
        jobs,
        start,
        accept,
        output / "failures.jsonl",
    )
    published = state["published"]
    current = _write_progress(output, training, published, outcomes, jobs)
    crashed = [r["batch"] for r in outcomes if r["status"] == "crashed"]
    blocked = min(crashed) if crashed and not state["stopped_at_target"] else None
    if blocked is not None:
        logger.error("Partia %s z awarią; dokończ przez --resume", blocked)
    _write_result(output, published, current, target, blocked)
    return published


def _retry(snapshot, output, raw, training, target, jobs, start):
    if "retry" not in raw["calibration"]:
        raise ValueError("worker bez calibration.retry; wymagany nowy eksperyment")
    settings = raw["calibration"]["retry"]
    published = Path(json.loads((output / "result.json").read_text())["registry"])
    attempt, again = next_attempt(output)
    folder = output / attempt
    checkpoint = folder / "publication"
    if again and checkpoint.exists():
        return _publish_retry(output, checkpoint)
    previous = pd.read_csv(output / "outcomes.csv", dtype={"route_id": str})
    if again:
        # Nieukończone podejście nie zmienia bazy wyboru linii i warm-startów.
        # Odtwarza to także CSV zapisane przez starszy kod przed result.json.
        previous = previous.loc[previous.attempt.ne(attempt)]
    routes = failed_routes(previous)
    if not routes:
        logger.info("Brak linii failed do retry")
        return published
    accepted = accepted_params(published)
    segments = route_segments(snapshot)
    corridor = list(map(str, raw["calibration"]["corridor"]["routes"]))
    warm, rows = plan_retry(
        routes,
        lambda route: choose_warm_start(
            route, accepted, segments, corridor, settings["min_shared_segments"]
        ),
        attempt,
    )
    warm_file = folder / "warm_start.yaml"
    text = yaml.safe_dump(warm, sort_keys=True)
    # Katalog powstaje dopiero z gotowym plikiem warm-startu, więc nieudane
    # przygotowanie nie zostawia retry, którego nie da się wznowić.
    if again and warm_file.read_text() != text:
        raise ValueError("zmienione wejścia retry; nowy eksperyment")
    if not again:
        folder.mkdir()
        warm_file.write_text(text)
        append_failures(output / "failures.jsonl", rows)
    published_rows = previous.loc[_published(previous) & previous.batch.notna()]
    origin = published_rows.groupby("route_id").batch.last().astype(int)
    # Osobny katalog na linię: kilka linii z jednej pierwotnej partii nie dzieli
    # raportu ani blokady fitu.
    batch_jobs = sorted(
        (
            int(origin[route]),
            folder / f"batch-{int(origin[route]):03d}-{route}",
            [route],
        )
        for route in warm
    )

    def retry_start(batch, batch_routes, resume_batch):
        return start(
            batch,
            batch_routes,
            resume_batch,
            ("--warm-start", str(warm_file.resolve()), "--attempt", attempt),
        )

    current = coverage(training, published, official_outcomes(previous))
    _write_result(output, published, current, target, retry_attempt=attempt)
    outcomes = queue_batches(
        batch_jobs,
        jobs,
        retry_start,
        lambda number, results, outcomes: True,
        output / "failures.jsonl",
        attempt=attempt,
    )
    if any(r["status"] == "crashed" for r in outcomes):
        combined = (
            previous.to_dict("records")
            + rows
            + [{**row, "published": False} for row in outcomes]
        )
        current = _write_progress(output, training, published, combined, jobs)
        _write_result(
            output,
            published,
            current,
            target,
            min(r["batch"] for r in outcomes if r["status"] == "crashed"),
            retry_attempt=attempt,
        )
        logger.warning("Retry %s z awarią; uruchom ponownie z --resume", attempt)
        return published
    registry = output / "registries" / attempt
    build_registry(
        published,
        [
            folder
            / f"batch-{r['batch']:03d}-{r['route_id']}"
            / f"report/route-{r['route_id']}/route.yaml"
            for r in outcomes
            if r["status"] == "ok"
        ],
        registry,
    )
    combined = previous.to_dict("records") + rows + outcomes
    # Najpierw utrwalamy cały zestaw do publikacji. Istnienie rejestru nie oznacza
    # jeszcze, że CSV i JSON wskazują nowe modele.
    with TemporaryDirectory(prefix=".publication-", dir=folder) as temporary:
        staging = Path(temporary)
        current = _write_progress(staging, training, registry, combined, jobs)
        _write_result(staging, registry, current, target)
        create_snapshot(
            folder,
            "publication",
            {"attempt": attempt},
            {},
            {
                name: staging / name
                for name in ("outcomes.csv", "coverage.csv", "result.json")
            },
        )
    return _publish_retry(output, checkpoint)


def main():
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--route-jobs",
        type=parse_route_jobs,
        help="liczba jednoczesnych partii albo auto (domyślnie config)",
    )
    parser.add_argument("--retry-failed", action="store_true")
    args = parser.parse_args()
    setup_logging()
    run(
        args.snapshot.resolve(),
        args.output.resolve(),
        resume=args.resume,
        route_jobs=args.route_jobs,
        retry_failed=args.retry_failed,
    )
    result = args.output.resolve() / "result.json"
    if result.exists() and not json.loads(result.read_text()).get("complete", True):
        # Niezerowy kod: skrypt lub nocne uruchomienie nie uzna awarii za sukces.
        raise SystemExit(1)


if __name__ == "__main__":
    main()
