"""Niezmienne partycje wyników i kontrolowane wznowienie oceny."""

import json
from pathlib import Path
from uuid import uuid4

import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.split import identifier
from krakbus.observed.manifest import atomic_write_bytes


def runtime_fingerprint(
    root: Path, *, extra_files: tuple[str, ...] = ()
) -> dict[str, str]:
    """Przypina cały produkcyjny Python i jawne pomocnicze skrypty obliczeń.

    Args:
        root: Katalog repozytorium zawierający src.
        extra_files: Ścieżki skryptów względem root, np. importer i funkcje metryk.

    Returns:
        Mapa względna ścieżka -> SHA256, gotowa do zapisania w tożsamości run.json.
        Zmiana także przechodniej zależności w src zmienia tę mapę i blokuje wznowienie.

    Raises:
        FileNotFoundError: Brak jednego z jawnie wymaganych skryptów.
    """
    files = {str(path.relative_to(root)): path for path in (root / "src").rglob("*.py")}
    files.update({name: root / name for name in extra_files})
    return {name: sha256(path) for name, path in sorted(files.items())}


def open_run(output: Path, identity: dict, *, resume: bool) -> dict:
    """Otwiera manifest uruchomienia lub sprawdza zgodność tożsamości przy wznowieniu.

    Args:
        output: Docelowy katalog artefaktu lub plik wynikowy.
        identity: Tożsamość wejść i parametrów uruchomienia zapisywana w manifeście.
        resume: Czy wznowić istniejące uruchomienie po sprawdzeniu tożsamości wejść.

    Returns:
        Rekord manifestu `run.json` dla bieżącego uruchomienia.

    Raises:
        ValueError: Gdy wznowienie jest niedozwolone lub tożsamość istniejącego
            uruchomienia jest inna.
    """
    identity = json.loads(json.dumps(identity, sort_keys=True, allow_nan=False))
    manifest = output / "run.json"
    if output.exists():
        if not resume:
            raise ValueError("katalog istnieje; wymagane --resume")
        if not manifest.is_file():
            raise ValueError("brak manifestu uruchomienia; użyj nowego katalogu")
        record = json.loads(manifest.read_text())
        if record.get("schema_version") != 1 or record.get("identity") != identity:
            raise ValueError("zmieniona tożsamość uruchomienia; nowy katalog")
        for partition in sorted((output / "partitions").glob("*")):
            if partition.is_dir() and not partition.name.startswith("."):
                completed_partition(output, partition.name)
        return record
    output.mkdir(parents=True)
    record = {"schema_version": 1, "identity": identity}
    atomic_write_bytes(manifest, json.dumps(record, indent=2, sort_keys=True).encode())
    return record


def completed_partition(output: Path, key: str) -> bool:
    """Sprawdza manifest i integralność ukończonej partycji.

    Args:
        output: Docelowy katalog artefaktu lub plik wynikowy.
        key: Unikalny identyfikator partycji wynikowej.

    Returns:
        True dla poprawnej partycji o zgodnym kluczu; False dla brakującej lub
        uszkodzonej.
    """
    partition = output / "partitions" / identifier(key)
    if not (partition / "snapshot.json").is_file():
        return False
    record = verify_snapshot(partition)
    return record["metadata"] == {"key": key}


def write_partition(
    output: Path,
    key: str,
    tables: dict[str, pd.DataFrame],
    *,
    sources: dict[str, Path] | None = None,
    expected_sources: dict[str, str] | None = None,
) -> Path:
    """Publikuje niezmienną partycję tabel i plików z kontrolą sum źródeł.

    Args:
        output: Docelowy katalog artefaktu lub plik wynikowy.
        key: Unikalny identyfikator partycji wynikowej.
        tables: Przypisanie względnej nazwy pliku Parquet do zapisywanej ramki.
        sources: Dodatkowe pliki źródłowe do skopiowania do migawki; None oznacza brak.
        expected_sources: Oczekiwane sumy SHA-256 źródeł, kontrolujące zmianę podczas
            zapisu.

    Returns:
        Ścieżka zweryfikowanej migawki partycji.
    """
    identifier(key)
    if not (output / "run.json").is_file():
        raise ValueError("brak manifestu uruchomienia")
    target = output / "partitions" / key
    if target.exists():
        if (target / "snapshot.json").exists():
            raise ValueError("partycja już istnieje; nie nadpisujemy wyników")
        target.rename(target.with_name(f".incomplete-{key}-{uuid4().hex}"))
    return create_snapshot(
        output / "partitions",
        key,
        {"key": key},
        tables,
        sources or {},
        expected_sources=expected_sources,
    )
