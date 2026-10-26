"""Nowe dni oceny jako nowa migawka, bez przebudowy treningu M3."""

import argparse
import tempfile
from copy import deepcopy
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.prepare import inspect_inputs
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import DEFAULT_CONFIG, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.days import DayStats, classify_day, load_special_days
from krakbus.observed.events import index_schedule
from krakbus.observed.store import day_path, load_days
from krakbus.sim.network import build_network


def cohort_days(registry, split, special):
    """Wyznacza kohorty oceny z rejestru dni i zamrożonego podziału.

    Args:
        registry: Ramka rejestru dni z datą, statusem i dniem tygodnia.
        split: Zamrożony podział dat na role kalibracyjne i walidacyjne.
        special: Zbiór dat YYYY-MM-DD uznanych za specjalne.

    Returns:
        Przypisanie nazw kohort do dat obsługi, zgodne z jakością i rodzajem dnia.
    """
    result = {
        "valid": list(split["valid"]),
        "out_of_time": [],
        "weekend": [],
        "special": [],
    }
    cutoff = max(split["calib"] + split["valid"])
    for row in registry.sort_values("service_date").itertuples(index=False):
        day = row.service_date
        if row.status != "complete" or day in split["calib"] or day in split["valid"]:
            continue
        if day in special:
            result["special"].append(day)
        elif pd.Timestamp(day).dayofweek >= 5:
            result["weekend"].append(day)
        elif day > cutoff and day not in split.get("excluded", []):
            result["out_of_time"].append(day)
    return result


def refresh(snapshot: Path, output: Path, config: Path = DEFAULT_CONFIG):
    """Buduje odświeżoną migawkę oceny przy zachowaniu danych kalibracyjnych.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.
        output: Docelowy katalog artefaktu lub plik wynikowy.
        config: Ścieżka konfiguracji YAML zawierającej protokół walidacji.

    Returns:
        Ścieżka nowej migawki z dodatkowymi dniami oceny i zaktualizowanym protokołem.
    """
    record = verify_snapshot(snapshot)
    metadata = deepcopy(record["metadata"])
    cfg = load_config(config)
    registry = load_days(cfg.data.processed_dir)
    special = load_special_days(cfg.days.special_days_file)
    # Special status precedes gap checks in the pipeline. Require ordinary
    # completeness too, so a special day with gaps cannot enter this assessment.
    for index, row in registry.loc[registry.status.eq("special")].iterrows():
        stats = DayStats(**{name: row[name] for name in DayStats.__dataclass_fields__})
        registry.loc[index, "status"] = classify_day(
            stats, {}, cfg.days, cfg.data.timezone
        )[0]
    cohorts = cohort_days(registry, metadata["split"], set(special))
    days = sorted({day for dates in cohorts.values() for day in dates})
    new_days = sorted(set(days) - set(metadata["split"]["valid"]))
    fingerprints, _ = (
        inspect_inputs(cfg.data.processed_dir, new_days) if new_days else ({}, None)
    )
    static = cfg.data.raw_dir / "static"
    feeds = {path: sha256(path) for path in sorted(static.glob("GTFS_KRK_A_*.zip"))}
    schedule = load_schedule(static)
    index = index_schedule(schedule)
    sources = {name: snapshot / name for name in record["files"]}
    sources["parent-snapshot.json"] = snapshot / "snapshot.json"
    tables = {"stops.parquet": schedule.stops}
    for day in days:
        if day not in metadata["networks"]:
            network = build_network(index, day, cfg.data.timezone)
            metadata["networks"][day] = {"day_start": network.day_start}
            tables.update(
                {
                    f"network/{day}/{name}.parquet": table
                    for name, table in {
                        "trips": network.trips.reset_index(),
                        "stop_times": network.stop_times,
                        "segments": network.segments.reset_index(),
                    }.items()
                }
            )
        if day in new_days:
            for kind in ("events", "chains"):
                sources[f"raw/{kind}/{day}.parquet"] = day_path(
                    cfg.data.processed_dir, day, kind
                )
    if any(sha256(path) != digest for path, digest in feeds.items()):
        raise ValueError("GTFS zmienił się podczas przygotowania oceny")
    sources.pop("stops.parquet", None)
    metadata["split"]["additional"] = sorted(
        set(metadata["split"].get("additional", [])) | set(new_days)
    )
    metadata["evaluation_cohorts"] = cohorts
    metadata["evaluation_gtfs"] = {path.name: digest for path, digest in feeds.items()}
    metadata["evaluation_fingerprints"] = fingerprints
    expected = {
        name: record["files"][name]
        for name in sources
        if name in record["files"] and name not in tables
    }
    expected.update(
        {
            f"raw/{kind}/{day}.parquet": fingerprints[day][kind]
            for day in new_days
            for kind in ("events", "chains")
        }
    )
    raw_config = yaml.safe_load(config.read_text())
    raw_config["validation"]["cohorts"] = cohorts
    with tempfile.TemporaryDirectory(prefix="m4-refresh-") as folder:
        protocol_path = Path(folder) / "protocol.yaml"
        protocol_path.write_text(yaml.safe_dump(raw_config, sort_keys=False))
        sources["evaluation-protocol.yaml"] = protocol_path
        result = create_snapshot(
            output.parent,
            output.name,
            metadata,
            tables,
            sources,
            expected_sources=expected,
        )
    if calibration_identity(verify_snapshot(result)) != calibration_identity(record):
        raise ValueError("odświeżenie naruszyło tożsamość treningu")
    return result


def main():
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    refresh(args.snapshot, args.output, args.config)


if __name__ == "__main__":
    main()
