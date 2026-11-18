"""Sprawdza końcowe pakiety i utrwala wspólne identyfikatory par scenariuszy."""

import json
import shutil
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT

PACKAGES = {
    "unity-demo-v1": "final_v1",
    "unity-arena-v1": "final_v1_arena",
    "unity-reserve-v1": "final_v1_reserve",
}


def main():
    """Publikuje wyłącznie zweryfikowane pliki, bez zmiany próbek i czasów JSONL."""
    root = ROOT / "data/processed/final-v1"
    manifest = {}
    for folder, name in PACKAGES.items():
        source = root / folder
        target = ROOT / "unity/Assets/StreamingAssets/data" / name
        record = json.loads((source / "manifest.json").read_text())
        # Walidacja przed publikacją nie zmienia danych liczbowych ani źródła modelu.
        for file, checksum in record["files"].items():
            if sha256(source / file) != checksum:
                raise ValueError("zmieniony plik pakietu: " + file)
        if folder == "unity-demo-v1":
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
            pd.read_parquet(reference, columns=columns).to_parquet(
                source / "schedule-stops.parquet", index=False
            )
            shutil.copyfile(
                source / "schedule-stops.parquet", target / "schedule-stops.parquet"
            )
        network = sha256(source / "network.json")
        for meta_path in source.glob("*.meta.json"):
            meta = json.loads(meta_path.read_text())
            data_path = meta_path.with_name(
                meta_path.name.replace(".meta.json", ".jsonl")
            )
            if meta["sha256"] != sha256(data_path):
                raise ValueError("nagłówek nie odpowiada próbkom")
            if meta["source"] == "sim":
                meta["scenario_pair_id"] = (
                    f"final-v1:{meta['selected_model_sha256']}:{network}:{record['service_date']}:{record['seed']}"
                )
                meta["pairing_producer_sha256"] = sha256(Path(__file__))
                meta_path.write_text(
                    json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
                )
                shutil.copyfile(meta_path, target / meta_path.name)
        record["pairing_producer_sha256"] = sha256(Path(__file__))
        record["files"] = {
            p.name: sha256(p)
            for p in sorted(source.iterdir())
            if p.is_file() and p.name != "manifest.json"
        }
        (source / "manifest.json").write_text(
            json.dumps(record, ensure_ascii=False, indent=2) + "\n"
        )
        shutil.copyfile(source / "manifest.json", target / "manifest.json")
        for file, checksum in record["files"].items():
            if sha256(target / file) != checksum:
                raise ValueError("niespójna opublikowana kopia: " + file)
        manifest[name] = record
    destination = ROOT / "docs/benchmarks/final-v1/unity-exports.json"
    destination.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
