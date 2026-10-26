"""Wersjonowane podziały dni; nowe dane domyślnie wyłącznie do valid."""

import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import yaml

from krakbus.observed.manifest import atomic_write_bytes
from krakbus.observed.split import day_type, propose_split


def digest(value: object) -> str:
    """Oblicza skrót SHA-256 kanonicznego zapisu JSON.

    Args:
        value: Wartość serializowalna do JSON.

    Returns:
        Szesnastkowy skrót wartości serializowanej z posortowanymi kluczami.
    """
    return hashlib.sha256(json.dumps(value, sort_keys=True).encode()).hexdigest()


def identifier(value: str) -> str:
    """Sprawdza bezpieczny identyfikator wersji podziału lub eksperymentu.

    Args:
        value: Identyfikator do sprawdzenia.

    Returns:
        Niezmieniony identyfikator po sprawdzeniu dozwolonego formatu.
    """
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", value):
        raise ValueError(f"niepoprawny identyfikator: {value}")
    return value


def eligible(registry: pd.DataFrame, special: set[str]) -> list[str]:
    """Wybiera kompletne dni robocze poza listą dni specjalnych.

    Args:
        registry: Rejestr dni z kolumnami status i service_date.
        special: Daty dni specjalnych wyłączanych z kwalifikacji.

    Returns:
        Posortowane unikalne daty kwalifikujące się do podziału.
    """
    return sorted(
        registry.loc[
            registry.status.eq("complete")
            & registry.service_date.map(lambda d: day_type(d) == "roboczy")
            & ~registry.service_date.isin(special),
            "service_date",
        ].unique()
    )


def propose(
    registry: pd.DataFrame,
    generations: pd.Series,
    special: set[str],
    *,
    parent: dict | None = None,
    extend: list[str] | None = None,
    valid_fraction: float = 0.34,
    manifest: str = "",
    fingerprints: dict | None = None,
) -> dict:
    """Proponuje wersjonowany podział dni z ochroną istniejącego valid.

    Czysty preview. Zwraca rodzica bez zmian, jeśli nie zmieniły się przypisania. Całe
    istniejące valid jest chronione (konserwatywnie także przed pierwszą oceną).
    Przekazanie nowej daty w extend jest jedynym sposobem dodania jej do calib.

    Args:
        registry: Rejestr dni z kolumnami status i service_date.
        generations: Seria przypisująca datom generację GTFS.
        special: Daty dni specjalnych wyłączanych z kwalifikacji.
        parent: Poprzednia wersja podziału albo None przy pierwszym podziale.
        extend: Daty jawnie dodawane do calib.
        valid_fraction: Udział dni valid przy początkowym podziale, pomiędzy 0 a 0.5.
        manifest: Tożsamość manifestu wejściowego.
        fingerprints: Skróty wejść przypisane do dat i plików.

    Returns:
        Nowy podział calib/valid lub niezmieniony rodzic przy braku zmian.

    Raises:
        ValueError: Valid_fraction musi być pomiędzy 0 a 0.5; brak pokolenia GTFS dla
            kwalifikujących się dni; wymagane niepuste calib i valid; brak lub
            niepoprawny status zamrożonego dnia; nie wolno przenosić valid do calib;
            rozszerzenie wymaga pełnych dni roboczych; rozszerzenie wymaga rodzica.
    """
    days = eligible(registry, special)
    if not 0 < valid_fraction < 0.5:
        raise ValueError("valid_fraction musi być pomiędzy 0 a 0.5")
    if set(days) - set(generations.index):
        raise ValueError("brak pokolenia GTFS dla kwalifikujących się dni")
    if parent:
        if set(parent["calib"] + parent["valid"]) - set(days):
            raise ValueError("brak lub niepoprawny status zamrożonego dnia")
        if set(extend or []) & set(parent["valid"]):
            raise ValueError("nie wolno przenosić valid do calib")
        if set(extend or []) - set(days):
            raise ValueError("rozszerzenie wymaga pełnych dni roboczych")
        calib = sorted(set(parent["calib"]) | set(extend or []))
        valid = sorted(set(days) - set(calib) - set(parent["excluded"]))
        if calib == parent["calib"] and valid == parent["valid"]:
            return parent
    else:
        if extend:
            raise ValueError("rozszerzenie wymaga rodzica")
        table = propose_split(generations.loc[days], valid_fraction)
        calib = table.loc[table.role.eq("calib"), "service_date"].tolist()
        valid = table.loc[table.role.eq("valid"), "service_date"].tolist()
    if not calib or not valid:
        raise ValueError("wymagane niepuste calib i valid")
    body = {
        "schema_version": 1,
        "parent_id": parent["split_id"] if parent else None,
        "calib": calib,
        "valid": valid,
        "excluded": sorted(special | set(parent["excluded"] if parent else [])),
        "generations": {d: str(generations[d]) for d in calib + valid},
        "manifest_hash": manifest,
        "fingerprints": fingerprints or {},
    }
    body["split_id"] = "s-" + digest(body)[:16]
    body["frozen_at"] = datetime.now(UTC).isoformat()
    return body


def save_split(split: dict, config_dir: Path, *, activate: bool = False) -> Path:
    """Zapisuje niezmienną wersję podziału i opcjonalnie aktywuje jej kopię.

    Nie nadpisuje wersji; aktywna kopia aktualizowana tylko jawnie.

    Args:
        split: Wersjonowany podział dat na calib i valid.
        config_dir: Katalog wersjonowanych podziałów.
        activate: Czy zaktualizować również aktywną kopię podziału.

    Returns:
        Ścieżka wersjonowanego pliku podziału.
    """
    path = config_dir / "calib" / "splits" / (identifier(split["split_id"]) + ".yaml")
    if path.exists():
        if yaml.safe_load(path.read_text()) != split:
            raise ValueError(f"niezmienna wersja już istnieje: {path}")
        blob = path.read_bytes()
    else:
        blob = yaml.safe_dump(split, sort_keys=False, allow_unicode=True).encode()
        atomic_write_bytes(path, blob)
    if activate:
        atomic_write_bytes(config_dir / "days_split.yaml", blob)
    return path
