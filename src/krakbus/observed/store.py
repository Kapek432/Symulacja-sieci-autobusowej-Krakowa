"""Odczyt przetworzonych danych dzien po dniu z `data/processed/events/` i `chains/`."""

from pathlib import Path

import pandas as pd

from krakbus.config import load_config
from krakbus.observed.days import COMPLETE

KINDS = ("events", "chains")


def day_path(processed_dir: Path, day: str, kind: str = "events") -> Path:
    """Plik dnia `day` danego rodzaju (`events` albo `chains`).

    Args:
        processed_dir: Katalog przetworzonych danych z `days.csv`, `events/` i
            `chains/`; None używa konfiguracji.
        day: Data obsługi w formacie YYYY-MM-DD.
        kind: Rodzaj partycji: `events` albo `chains`.

    Returns:
        Ścieżka `<processed_dir>/<kind>/<day>.parquet`; nie sprawdza istnienia pliku.
    """
    return processed_dir / kind / f"{day}.parquet"


def load_days(processed_dir: Path | None = None) -> pd.DataFrame:
    """Wczytuje rejestr `days.csv`.

    Args:
        processed_dir: Katalog przetworzonych danych z `days.csv`, `events/` i
            `chains/`; None używa konfiguracji.

    Returns:
        Rejestr `days.csv` z tekstową kolumną `service_date` i statusami dni.
    """
    processed_dir = processed_dir or load_config().data.processed_dir
    return pd.read_csv(processed_dir / "days.csv", dtype={"service_date": str})


def select_days(
    registry: pd.DataFrame,
    days: list[str] | None = None,
    statuses: tuple[str, ...] | None = (COMPLETE,),
) -> list[str]:
    """Daty z rejestru o podanych statusach (None = dowolny), opcjonalnie zawezone do `days`.

    Args:
        registry: Rejestr dni z kolumnami `service_date` i `status`.
        days: Daty YYYY-MM-DD do uwzględnienia; None oznacza wszystkie dostępne daty.
        statuses: Dopuszczalne statusy rejestru dni; None wyłącza filtrowanie.

    Returns:
        Posortowane daty obsługi spełniające oba filtry; pusta lista przy braku
        dopasowań.
    """
    sel = registry
    if statuses is not None:
        sel = sel[sel["status"].isin(statuses)]
    if days is not None:
        sel = sel[sel["service_date"].isin(days)]
    return sorted(sel["service_date"])


def _load(
    kind: str,
    days: list[str] | None,
    statuses: tuple[str, ...] | None,
    processed_dir: Path | None,
    columns: list[str] | None,
) -> pd.DataFrame:
    processed_dir = processed_dir or load_config().data.processed_dir
    chosen = select_days(load_days(processed_dir), days, statuses)
    paths = [day_path(processed_dir, d, kind) for d in chosen]
    frames = [pd.read_parquet(p, columns=columns) for p in paths if p.exists()]
    if not frames:
        return pd.DataFrame(columns=columns)
    return pd.concat(frames, ignore_index=True)


def load_events(
    days: list[str] | None = None,
    statuses: tuple[str, ...] | None = (COMPLETE,),
    processed_dir: Path | None = None,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """Zdarzenia z wybranych dni, domyslnie wszystkich dni `complete`.

    Args:
        days: daty YYYY-MM-DD do wczytania (None = wszystkie z rejestru).
        statuses: dopuszczalne statusy z `days.csv`; None wylacza filtr.
        processed_dir: katalog z `days.csv` i `events/` (domyslnie z configu).
        columns: kolumny do wczytania (None = wszystkie).

    Returns:
        Połączone zdarzenia; brakujące pliki dni są pomijane, brak danych daje pustą
        ramkę z żądanymi kolumnami.
    """
    return _load("events", days, statuses, processed_dir, columns)


def load_chains(
    days: list[str] | None = None,
    statuses: tuple[str, ...] | None = (COMPLETE,),
    processed_dir: Path | None = None,
    columns: list[str] | None = None,
) -> pd.DataFrame:
    """Lancuchy kursow (`krakbus.observed.chains.CHAIN_COLUMNS`) z wybranych dni; argumenty jak w `load_events`.

    Args:
        days: Daty YYYY-MM-DD do uwzględnienia; None oznacza wszystkie dostępne daty.
        statuses: Dopuszczalne statusy rejestru dni; None wyłącza filtrowanie.
        processed_dir: Katalog przetworzonych danych z `days.csv`, `events/` i
            `chains/`; None używa konfiguracji.
        columns: Nazwy kolumn do odczytu; None oznacza wszystkie kolumny.

    Returns:
        Połączone ramki `CHAIN_COLUMNS`; brakujące pliki dni są pomijane, brak danych
        daje pustą ramkę z żądanymi kolumnami.
    """
    return _load("chains", days, statuses, processed_dir, columns)
