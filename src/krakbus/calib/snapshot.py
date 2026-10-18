"""Niezmienne, samowystarczalne migawki wejść eksperymentu."""

import hashlib
import json
import os
import shutil
import tempfile
from pathlib import Path

import pandas as pd

from krakbus.calib.split import identifier


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def _inside(root: Path, name: str) -> Path:
    path = root / name
    if not path.resolve().is_relative_to(root.resolve()):
        raise ValueError("ścieżka poza migawką")
    if name == "snapshot.json":
        raise ValueError("nazwa zarezerwowana")
    return path


def verify_snapshot(path: Path) -> dict:
    """Wznowienie korzysta wyłącznie z kopii; obecny pipeline jest nieistotny."""
    meta = json.loads((path / "snapshot.json").read_text())
    for name, checksum in meta["files"].items():
        file = _inside(path, name)
        if not file.is_file() or sha256(file) != checksum:
            raise ValueError(f"SHA migawki nie zgadza się: {name}")
    return meta


def create_snapshot(
    root: Path,
    experiment_id: str,
    metadata: dict,
    tables: dict[str, pd.DataFrame],
    sources: dict[str, Path],
    *,
    expected_sources: dict[str, str] | None = None,
) -> Path:
    """Najpierw kompletny staging; żaden przerwany zapis nie staje się eksperymentem.

    Zwykłe powtórzenie sprawdza konfigurację, źródła i przygotowane tabele.
    Wznowienie starego badania po zmianie pipeline: verify_snapshot, bez create.
    """
    metadata = json.loads(json.dumps(metadata))
    target = root / identifier(experiment_id)
    checks = {name: sha256(path) for name, path in sources.items()}
    if expected_sources is not None and any(
        checks.get(k) != v for k, v in expected_sources.items()
    ):
        raise ValueError("zmieniona rewizja źródeł od przygotowania tabel")
    if set(tables) & set(sources):
        raise ValueError("powtórzone nazwy wejść")
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".preparing-", dir=root) as staging:
        tmp = Path(staging)
        for name, table in tables.items():
            dst = _inside(tmp, name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            table.to_parquet(dst, index=False)
        for name, path in sources.items():
            dst = _inside(tmp, name)
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, dst)
            if sha256(dst) != checks[name]:
                raise ValueError(f"źródło zmieniło się w trakcie kopiowania: {path}")
        files = {
            name: sha256(_inside(tmp, name))
            for name in sorted(set(tables) | set(sources))
        }
        meta = {
            "schema_version": 1,
            "metadata": metadata,
            "sources": checks,
            "files": files,
        }
        if target.exists():
            old = verify_snapshot(target)
            if old != meta:
                raise ValueError("zmienione wejścia; wymagany nowy experiment_id")
            return target
        (tmp / "snapshot.json").write_text(json.dumps(meta, indent=2, sort_keys=True))
        os.rename(tmp, target)
    return target


def load_support(path: Path):
    """Odtwarza ustalone wsparcie bez ponownej selekcji z bieżących obserwacji."""
    from krakbus.calib.summary import Settings, Support

    meta = verify_snapshot(path)["metadata"]
    settings = meta["settings"].copy()
    for name in ["quantiles", "reserve_bins_s"]:
        settings[name] = tuple(settings[name])
    settings["periods"] = {k: tuple(v) for k, v in settings["periods"].items()}
    return Support(
        pd.read_parquet(path / "observed.parquet"),
        pd.read_parquet(path / "support/segments.parquet"),
        pd.read_parquet(path / "support/loops.parquet"),
        Settings(**settings),
        meta["coverage"],
    )


def load_network(path: Path, day: str):
    """Odtwarza Network z migawki, bez ładowania aktualnego feedu GTFS."""
    from krakbus.sim.network import Network

    meta = verify_snapshot(path)["metadata"]
    info = meta["networks"][day]
    base = path / "network" / day
    return Network(
        day,
        info["day_start"],
        pd.read_parquet(base / "trips.parquet").set_index("trip_id"),
        pd.read_parquet(base / "stop_times.parquet"),
        pd.read_parquet(base / "segments.parquet").set_index("seg_id"),
    )
