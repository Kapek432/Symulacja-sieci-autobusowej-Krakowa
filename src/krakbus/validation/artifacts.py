"""Niezmienne partycje wyników i kontrolowane wznowienie oceny."""

import json
from pathlib import Path
from uuid import uuid4

import pandas as pd

from krakbus.calib.snapshot import create_snapshot, verify_snapshot
from krakbus.calib.split import identifier
from krakbus.observed.manifest import atomic_write_bytes


def open_run(output: Path, identity: dict, *, resume: bool) -> dict:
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
