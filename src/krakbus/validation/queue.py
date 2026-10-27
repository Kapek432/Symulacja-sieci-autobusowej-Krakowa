"""Równoległe procesy partii z publikacją wyników ściśle w kolejności listy."""

import logging
import math
import os
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

logger = logging.getLogger(__name__)


class Handle(Protocol):
    """Uchwyt uruchomionego procesu; spełnia go `subprocess.Popen`."""

    def poll(self) -> int | None:
        """Zwraca kod wyjścia albo None, gdy proces nadal działa."""

    def terminate(self) -> None:
        """Prosi proces o zakończenie."""

    def wait(self, timeout: float | None = None) -> int:
        """Czeka na zakończenie procesu i zwraca jego kod wyjścia."""


@dataclass(frozen=True)
class JobResult:
    """Wynik uruchomionego joba.

    Attributes:
        job: Job z listy przekazanej do `run_ordered`.
        returncode: Kod wyjścia procesu; 0 także dla joba ukończonego wcześniej.
        published: Czy wynik został opublikowany przez `publish`.
    """

    job: Any
    returncode: int
    published: bool


def run_ordered(
    jobs: list,
    route_jobs: int,
    launch: Callable[[Any], Handle | None],
    publish: Callable[[Any], bool],
    *,
    poll_s: float = 1.0,
) -> list[JobResult]:
    """Uruchamia joby równolegle, a publikuje je w kolejności listy.

    Joby startują w kolejności listy, co najwyżej `route_jobs` naraz. Wynik joba k
    jest publikowany dopiero po opublikowaniu jobów 0..k-1, więc opublikowany zbiór
    nie zależy od liczby procesów ani od kolejności ich kończenia. Pierwszy niezerowy
    kod wyjścia blokuje publikację wszystkich dalszych jobów, ale ich nie zatrzymuje:
    ich artefakty zostają do późniejszego wznowienia.

    Args:
        jobs: Joby w kolejności publikacji.
        route_jobs: Maksymalna liczba jednocześnie działających procesów, >= 1.
        launch: Startuje job i zwraca uchwyt procesu albo None, gdy job jest już
            ukończony (traktowany jak kod 0, bez uruchamiania).
        publish: Publikuje udany job; False oznacza, że nie startujemy kolejnych.
        poll_s: Przerwa między odpytaniami procesów, w sekundach.

    Returns:
        Wyniki uruchomionych jobów w kolejności listy.

    Raises:
        ValueError: `route_jobs` mniejsze od 1.
    """
    if route_jobs < 1:
        raise ValueError("route_jobs musi być >= 1")
    running: dict[int, Handle] = {}
    codes: dict[int, int] = {}
    published: set[int] = set()
    started = 0
    cursor = 0
    blocked = stopped = False
    try:
        while True:
            changed = False
            for index, handle in list(running.items()):
                code = handle.poll()
                if code is not None:
                    codes[index] = code
                    del running[index]
                    changed = True
            # Publikacja tylko kolejnych zakończonych jobów: luka wstrzymuje dalsze.
            while not blocked and not stopped and cursor in codes:
                if codes[cursor] != 0:
                    blocked = True
                    logger.warning(
                        "job %s zakończony kodem %s; publikacja wstrzymana",
                        jobs[cursor],
                        codes[cursor],
                    )
                    break
                published.add(cursor)
                if not publish(jobs[cursor]):
                    stopped = True
                cursor += 1
                changed = True
            while not stopped and started < len(jobs) and len(running) < route_jobs:
                handle = launch(jobs[started])
                if handle is None:
                    codes[started] = 0
                else:
                    running[started] = handle
                started += 1
                changed = True
            # Job ukończony wcześniej (launch -> None) czeka na publikację w kolejnym
            # obrocie, dlatego koniec wymaga też pustej kolejki do publikacji.
            if (
                not running
                and (stopped or started == len(jobs))
                and (blocked or stopped or cursor == len(jobs))
            ):
                break
            if not changed:
                time.sleep(poll_s)
    except BaseException:
        for handle in running.values():
            handle.terminate()
        for handle in running.values():
            handle.wait()
        raise
    return [JobResult(jobs[i], codes[i], i in published) for i in sorted(codes)]


def available_cpus() -> int:
    """Zwraca liczbę procesorów dostępnych dla bieżącego procesu."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:
        return os.cpu_count() or 1


def available_memory_gib(meminfo: Path = Path("/proc/meminfo")) -> float | None:
    """Odczytuje pamięć dostępną bez wymiany (`MemAvailable`) w GiB.

    Args:
        meminfo: Plik w formacie `/proc/meminfo`.

    Returns:
        Dostępna pamięć w GiB albo None, gdy pliku lub pola brak.
    """
    try:
        lines = meminfo.read_text().splitlines()
    except OSError:
        return None
    for line in lines:
        name, _, value = line.partition(":")
        if name == "MemAvailable":
            # Jądro podaje wartość w kB (KiB).
            return int(value.split()[0]) / 1024**2
    return None


def parse_route_jobs(value: int | str) -> int | str:
    """Sprawdza ustawienie liczby jobów przed jakimkolwiek efektem ubocznym.

    Args:
        value: Liczba całkowita >= 1, ten sam tekst z CLI albo `auto`.

    Returns:
        `auto` albo liczba całkowita >= 1.

    Raises:
        ValueError: Ustawienie nie jest liczbą >= 1 ani `auto`.
    """
    if value == "auto":
        return value
    if isinstance(value, str) and value.isdigit():
        value = int(value)
    if isinstance(value, bool) or not isinstance(value, int) or value < 1:
        raise ValueError("route_jobs: liczba >= 1 albo auto")
    return value


def resolve_route_jobs(
    setting: int | str,
    *,
    batch_workers: int,
    memory_per_job_gib: float,
    memory_fraction: float,
    cpus: int,
    memory_gib: float | None,
) -> tuple[int, dict]:
    """Ustala liczbę jednoczesnych jobów linii dla danej maszyny.

    Args:
        setting: Liczba całkowita >= 1 (także jako tekst z CLI) albo `auto`.
        batch_workers: Procesy replikacji wewnątrz jednego joba.
        memory_per_job_gib: Szczytowa pamięć jednego joba z pomiaru, w GiB.
        memory_fraction: Część dostępnej pamięci, którą wolno zająć jobami.
        cpus: Procesory dostępne dla kolejki.
        memory_gib: Dostępna pamięć w GiB albo None, gdy nieznana.

    Returns:
        Liczba jobów i słownik uzasadnienia z ograniczeniami CPU i pamięci.

    Raises:
        ValueError: Ustawienie nie jest liczbą >= 1 ani `auto`.
    """
    setting = parse_route_jobs(setting)
    why = {"setting": setting, "cpus": cpus, "memory_gib": memory_gib}
    if setting == "auto":
        # +1: proces główny joba działa obok swojej puli replikacji.
        cpu_limit = max(1, cpus // (batch_workers + 1))
        memory_limit = (
            None
            if memory_gib is None
            else max(1, math.floor(memory_gib * memory_fraction / memory_per_job_gib))
        )
        jobs = cpu_limit if memory_limit is None else min(cpu_limit, memory_limit)
        if memory_limit is None:
            logger.warning("brak odczytu pamięci; route_jobs ograniczone tylko CPU")
        return jobs, {
            **why,
            "cpu_limit": cpu_limit,
            "memory_limit": memory_limit,
            "route_jobs": jobs,
        }
    return setting, {
        **why,
        "cpu_limit": None,
        "memory_limit": None,
        "route_jobs": setting,
    }
