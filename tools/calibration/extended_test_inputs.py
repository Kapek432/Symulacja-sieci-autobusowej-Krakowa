"""Kontroluje pochodzenie rozszerzonego TEST i dobór rozkładu dla obu okresów."""

import json
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network as _build_network
from krakbus.validation.artifacts import completed_partition, write_partition


@dataclass
class _Indexes:
    original: object
    extended: object
    new_days: frozenset


def source_lineage(root, selection):
    """Zwraca sumy źródeł oceny, sprawdzając zachowanie bazowej migawki SELECT."""
    raw = root / "raw-inputs"
    cohort = root / "cohort-inputs"
    actual = {
        key: sha256(path / "snapshot.json")
        for key, path in (("raw", raw), ("cohorts", cohort))
    }
    if all(actual[key] == selection[key] for key in actual):
        return actual
    base = root.with_name("final-v1")
    for key, name in (("raw", "raw-inputs"), ("cohorts", "cohort-inputs")):
        path = base / name
        if sha256(path / "snapshot.json") != selection[key]:
            raise ValueError(f"zmieniona migawka bazowa {name}")
        old = json.loads((path / "snapshot.json").read_text())
        new = json.loads((root / name / "snapshot.json").read_text())
        base_field = "base_raw_sha256" if key == "raw" else "base_cohort_sha256"
        if new["metadata"].get(base_field) != selection[key]:
            raise ValueError(f"brak powiązania rozszerzenia z SELECT: {name}")
        if any(
            new["files"].get(file) != digest for file, digest in old["files"].items()
        ):
            raise ValueError(f"rozszerzenie zmieniło zamrożone pliki: {name}")
        if key == "cohorts":
            before = old["metadata"]["cohorts"]
            after = new["metadata"]["cohorts"]
            if (
                any(after[k] != before[k] for k in before.keys() - {"test", "excluded"})
                or not set(before["test"]) < set(after["test"])
                or min(set(after["test"]) - set(before["test"]))
                <= max(before["test"] + before["special_test"])
            ):
                raise ValueError("rozszerzenie narusza chronologiczny podział")
    return actual


def evaluation_index(root):
    """Wybiera bazowy GTFS dla starych dób oraz rozszerzone archiwum dla nowych."""
    raw = root / "raw-inputs"
    meta = json.loads((raw / "snapshot.json").read_text())["metadata"]
    if "base_raw_sha256" not in meta:
        return index_schedule(load_schedule(raw / "static"))
    base = root.with_name("final-v1")
    old_manifest = base / "raw-inputs/snapshot.json"
    if sha256(old_manifest) != meta["base_raw_sha256"]:
        raise ValueError("inna bazowa wersja GTFS")
    old = json.loads((base / "cohort-inputs/snapshot.json").read_text())
    new = json.loads((root / "cohort-inputs/snapshot.json").read_text())
    dates = frozenset(new["metadata"]["cohorts"]["test"]) - set(
        old["metadata"]["cohorts"]["test"]
    )
    with TemporaryDirectory(prefix="krakbus-base-gtfs-") as directory:
        for name, digest in json.loads(old_manifest.read_text())["files"].items():
            if name.startswith("static/"):
                path = raw / name
                if sha256(path) != digest:
                    raise ValueError(f"zmieniony GTFS: {name}")
                (Path(directory) / path.name).symlink_to(path.resolve())
        before = index_schedule(load_schedule(Path(directory)))
    return _Indexes(before, index_schedule(load_schedule(raw / "static")), dates)


def build_network(index, day, timezone):
    """Buduje sieć doby z przypisanej wersji indeksu GTFS."""
    if isinstance(index, _Indexes):
        index = index.extended if day in index.new_days else index.original
    return _build_network(index, day, timezone)


def reuse_prior_days(root, output, identity, keys):
    """Kopiuje sprawdzone partycje bazowe dla niezmienionych dni i protokołu."""
    raw_meta = json.loads((root / "raw-inputs/snapshot.json").read_text())["metadata"]
    if "base_raw_sha256" not in raw_meta:
        return
    base = root.with_name("final-v1")
    source = base / output.name
    if not (source / "run.json").is_file():
        return
    old = json.loads((source / "run.json").read_text())["identity"]
    current_identity = json.loads(json.dumps(identity))
    differences = [key for key in keys if old.get(key) != current_identity.get(key)]
    if differences:
        raise ValueError(
            f"zmiana ustawień przebiegu {output.name}: {', '.join(differences)}"
        )
    source_days = set(old["days"])
    for part in sorted((source / "partitions").iterdir()):
        day = part.name.removeprefix("plans-")[:10]
        if day not in source_days or day not in identity["days"]:
            continue
        if not completed_partition(source, part.name):
            raise ValueError(f"niepełna partia bazowa: {part.name}")
        verified = verify_snapshot(part)
        if not completed_partition(output, part.name):
            write_partition(
                output,
                part.name,
                {},
                sources={n: part / n for n in verified["files"]},
                expected_sources=verified["files"],
            )
        current = verify_snapshot(output / "partitions" / part.name)
        if current["files"] != verified["files"]:
            raise ValueError(f"partia różni się od bazowej: {part.name}")
