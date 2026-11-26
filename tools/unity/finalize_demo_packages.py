"""Publikuje sprawdzone pakiety bez modyfikowania źródeł i z rozdzieleniem eksperymentów."""

import json
import shutil
import tempfile
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT

PACKAGES = {
    "unity-demo-v1": (
        "final_v1",
        {
            "des-city.meta.json": "city-incident",
            "incident.meta.json": "city-incident",
            "des-179.meta.json": "line-179",
        },
    ),
    "unity-arena-v1": (
        "final_v1_arena",
        {
            "arena_900.meta.json": "arena-frequency",
            "arena_1200.meta.json": "arena-frequency",
        },
    ),
    "unity-reserve-v1": (
        "final_v1_reserve",
        {
            name + ".meta.json": "reserve-decision"
            for name in ("control", "delay", "gap")
        },
    ),
}


def publish_package(source, target, families, schedule=None):
    """Buduje kompletną kopię w katalogu tymczasowym i podmienia ją z możliwością odzyskania.

    Args:
        source: Niezmienny katalog eksportu z manifestem SHA-256.
        target: Zarządzany katalog gotowej paczki Unity.
        families: Nazwa nagłówka -> tożsamość eksperymentu i jego porównywanej populacji.
        schedule: Opcjonalny plan zdarzeń; zapisywany tylko w publikowanej kopii.

    Returns:
        Manifest opublikowanych plików i tożsamość niezmienionego źródła.
    """
    source, target = Path(source), Path(target)
    record = json.loads((source / "manifest.json").read_text())
    for file, checksum in record["files"].items():
        if Path(file).name != file or sha256(source / file) != checksum:
            raise ValueError("zmieniony plik pakietu: " + file)
    network = sha256(source / "network.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    backup = target.with_name("." + target.name + ".previous")
    # Po przerwaniu pomiędzy dwoma rename odzyskujemy ostatnią całą publikację.
    if backup.exists() and not target.exists():
        backup.rename(target)
    with tempfile.TemporaryDirectory(
        prefix="." + target.name + "-stage-", dir=target.parent
    ) as temporary:
        stage = Path(temporary) / "bundle"
        stage.mkdir()
        for file in record["files"]:
            shutil.copy2(source / file, stage / file)
        if schedule is not None:
            schedule.to_parquet(stage / "schedule-stops.parquet", index=False)
        for path in stage.glob("*.meta.json"):
            meta = json.loads(path.read_text())
            data = path.with_name(path.name.replace(".meta.json", ".jsonl"))
            if meta["sha256"] != sha256(data):
                raise ValueError("nagłówek nie odpowiada próbkom")
            if meta["source"] == "sim":
                family = families[path.name]
                if not family:
                    raise ValueError("brak tożsamości eksperymentu")
                meta["scenario_family"] = family
                meta["scenario_pair_id"] = (
                    f"final-v1:{family}:{meta['selected_model_sha256']}:{network}:{record['service_date']}:{record['seed']}"
                )
                meta["pairing_producer_sha256"] = sha256(Path(__file__))
                path.write_text(json.dumps(meta, ensure_ascii=False, indent=2) + "\n")
        published = record | {
            "source_manifest_sha256": sha256(source / "manifest.json"),
            "pairing_producer_sha256": sha256(Path(__file__)),
            "scenario_families": families,
            "files": {p.name: sha256(p) for p in sorted(stage.iterdir())},
        }
        (stage / "manifest.json").write_text(
            json.dumps(published, ensure_ascii=False, indent=2) + "\n"
        )
        # Dopiero kompletna kopia zastępuje poprzednią. Błąd kopiowania nie rusza target.
        if backup.exists():
            shutil.rmtree(backup)
        if target.exists():
            target.rename(backup)
        try:
            stage.rename(target)
        except OSError:
            if backup.exists() and not target.exists():
                backup.rename(target)
            raise
        if backup.exists():
            shutil.rmtree(backup)
    return published


def main():
    """Publikuje trzy końcowe paczki oraz publiczny indeks ich pochodzenia."""
    root = ROOT / "data/processed/final-v1"
    manifest = {}
    for folder, (name, families) in PACKAGES.items():
        source = root / folder
        schedule = None
        if folder == "unity-demo-v1":
            record = json.loads((source / "manifest.json").read_text())
            reference = (
                root
                / "comparison-detailed-test-v1/partitions"
                / record["service_date"]
                / "example-m3-events.parquet"
            )
            if sha256(reference) != record["sources"]["reference_events_sha256"]:
                raise ValueError("zmieniony plan źródłowego przebiegu TEST")
            columns = [
                "service_date",
                "trip_id",
                "stop_sequence",
                "route_id",
                "vehicle_id",
                "stop_id",
                "arr_s",
                "dep_s",
            ]
            schedule = pd.read_parquet(reference, columns=columns)
        target = ROOT / "unity/Assets/StreamingAssets/data" / name
        manifest[name] = publish_package(source, target, families, schedule)
    destination = ROOT / "docs/benchmarks/final-v1/unity-exports.json"
    destination.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
