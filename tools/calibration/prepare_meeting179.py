"""Eksportuje wybrany kandydat 179 dla stałego dnia i seedu, bez wyboru pod obraz."""

import argparse
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256
from krakbus.config import load_config
from krakbus.observed.manifest import atomic_write_bytes, atomic_write_parquet
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import simulate
from krakbus.viz.des_replay import export_replay


def limit_to_window(rows: pd.DataFrame, start: float, end: float) -> pd.DataFrame:
    """Wycina okno z próbkami brzegowymi potrzebnymi do tej samej interpolacji.

    Args:
        rows: Pełny replay z unikalną parą vehicle_id/t.
        start: Początek okna w sekundach epoki.
        end: Koniec okna w sekundach epoki, nie mniejszy od początku.

    Returns:
        Próbki w oknie oraz najbliższe przed/po dla przecinających je trajektorii.
    """
    if end < start:
        raise ValueError("odwrócone okno")
    selected = []
    for _, group in rows.groupby("vehicle_id", sort=False):
        group = group.sort_values("t")
        if group.t.max() < start or group.t.min() > end:
            continue
        selected.append(
            pd.concat(
                [
                    group.loc[group.t.lt(start)].tail(1),
                    group.loc[group.t.ge(start) & group.t.le(end)],
                    group.loc[group.t.gt(end)].head(1),
                ]
            )
        )
    if not selected:
        raise ValueError("brak trajektorii w oknie GPS")
    return pd.concat(selected, ignore_index=True)


def trim_export(destination: Path, name: str, gps_meta: dict) -> dict:
    """Ogranicza nową paczkę DES do zegara GPS, zachowując pochodzenie pełnego runu.

    Args:
        destination: Katalog nowej, jeszcze niepublikowanej paczki.
        name: Rdzeń nazwy eksportu DES.
        gps_meta: Metadane GPS z granicami t_min/t_max.

    Returns:
        Metadane odchudzonej paczki wraz z diagnostyką pełnego eksportu.
    """
    from krakbus.viz.des_replay import write_replay

    path = destination / f"{name}.jsonl"
    meta = json.loads((destination / f"{name}.meta.json").read_text())
    # Numery kursów są identyfikatorami tekstowymi, także powyżej dokładności float64.
    # Automatyczna konwersja JSON mogłaby zmienić ich typ lub połączyć różne kursy.
    rows = pd.read_json(path, lines=True, dtype=False, convert_dates=False)
    clipped = limit_to_window(rows, gps_meta["t_min"], gps_meta["t_max"])
    meta["full_run_export"] = {
        key: meta[key]
        for key in ["rows", "vehicles", "accepted_trips", "sha256", "t_min", "t_max"]
    }
    meta |= {
        "rows": len(clipped),
        "vehicles": int(clipped.vehicle_id.nunique()),
        "accepted_trips": int(clipped.trip_id.nunique()),
        "t_min": float(clipped.t.min()),
        "t_max": float(clipped.t.max()),
        "display_window": {"t_min": gps_meta["t_min"], "t_max": gps_meta["t_max"]},
        "window_policy": "GPS window plus nearest boundary samples per intersecting track",
    }
    write_replay(clipped, meta, destination, name)
    return json.loads((destination / f"{name}.meta.json").read_text())


def prepare(root: Path, destination: Path) -> dict:
    """Tworzy osobną paczkę porównania GPS/DES 26.10.2026.

    Args:
        root: Katalog eksperymentu z zakończoną walidacją i eksportem GPS/network.
        destination: Nowy katalog paczki danych Unity; nie może już istnieć.

    Returns:
        Metadane przebiegu i ścieżki eksportu.
    """
    if destination.exists():
        raise ValueError("paczka już istnieje; nie nadpisujemy eksportów")
    source = root / "replay"
    gps = pd.read_json(
        source / "obs_179.jsonl", lines=True, dtype=False, convert_dates=False
    )
    assert set(gps.service_date.dropna()) == {"2026-10-26"}
    assert not gps.service_date.isna().any()
    config_path = Path("configs/experiments/179_20261027/fitted.yaml")
    config = load_sim_config(config_path)
    context = CalibrationContext.load(root / "validation", ["179"], partition="valid")
    day = "2026-10-26"
    label = "179_fit_20261027"
    events, run = simulate(
        context.networks[day],
        config,
        ["179"],
        label,
        0,
        "simpy",
        context.end_delays[day],
    )
    run |= {
        "gtfs_versions": [
            p.name for p in sorted(Path("data/raw_A/static").glob("*.zip"))
        ],
        "scope": label,
        "calibration_config_sha256": sha256(config_path),
        "calibration_snapshot_sha256": sha256(
            root / "calib/179-chronological-20261027-v1/snapshot.json"
        ),
        "model_status": "conditional_candidate_validation_incomplete",
        "scenario_name": "Kalibracja 27.10 - kandydat",
        "scenario_pair_id": "179-fit-20261027-20261026-s0",
    }
    out = root / "sim" / run["run_id"]
    if out.exists():
        raise ValueError("przebieg już istnieje")
    atomic_write_parquet(events, out / "events.parquet")
    atomic_write_bytes(out / "run.json", json.dumps(run, indent=2).encode())
    destination.mkdir(parents=True)
    for name in ["network.json", "obs_179.jsonl", "obs_179.meta.json"]:
        shutil.copy2(source / name, destination / name)
    gps_meta_path = destination / "obs_179.meta.json"
    gps_meta = json.loads(gps_meta_path.read_text())
    gps_meta |= {
        "service_date": day,
        "sha256": sha256(destination / "obs_179.jsonl"),
        "network_sha256": sha256(destination / "network.json"),
    }
    gps_meta_path.write_text(json.dumps(gps_meta, indent=2))
    args = SimpleNamespace(
        sim=run["run_id"],
        network=destination / "network.json",
        routes=["179"],
        step_s=5,
        out=destination,
    )
    export_replay(
        args, load_config(Path("configs/experiments/179_20261027/pipeline.yaml"))
    )
    trim_export(destination, run["run_id"] + "_replay_179", gps_meta)
    print(json.dumps(run, indent=2), flush=True)
    return run


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.root, args.destination)
