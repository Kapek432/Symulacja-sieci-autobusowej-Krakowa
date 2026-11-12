"""Zachowuje stare doby oceny korytarza przy nowych wejściach kalibracji."""

import copy
import json

import yaml

from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.validation.protocol import load_protocol


def main():
    root = ROOT / "data/processed/scheduled-start-refit-v1"
    training = root / "training"
    old = ROOT / "data/processed/validation/m4-evaluation-inputs-v1"
    previous = ROOT / "data/processed/validation/m4-weekend-reviewed-v1/run.json"
    source = verify_snapshot(training)
    evaluated = verify_snapshot(old)
    protocol = copy.deepcopy(json.loads(previous.read_text())["identity"]["protocol"])
    protocol["cohorts"] = dict(protocol["cohorts"])
    days = {day for values in protocol["cohorts"].values() for day in values}
    if days & set(source["metadata"]["split"]["calib"]):
        raise ValueError("Nakładanie kalibracji i oceny")
    sources = {name: training / name for name in source["files"]}
    metadata = copy.deepcopy(source["metadata"])
    metadata["parent_training_identity"] = calibration_identity(source)
    metadata["parent_snapshot_sha256"] = sha256(training / "snapshot.json")
    metadata["evaluation_parent_sha256"] = sha256(old / "snapshot.json")
    metadata["evaluation_cohorts"] = protocol["cohorts"]
    metadata["split"]["additional"] = sorted(days - set(metadata["split"]["valid"]))
    metadata["evaluation_fingerprints"] = evaluated["metadata"][
        "evaluation_fingerprints"
    ]
    metadata["evaluation_gtfs"] = evaluated["metadata"]["evaluation_gtfs"]
    for day in sorted(days):
        name = f"raw/events/{day}.parquet"
        if (
            name in source["files"]
            and source["files"][name] != evaluated["files"][name]
        ):
            raise ValueError("Inne obserwacje doby oceny " + day)
        for name in evaluated["files"]:
            if name.startswith(f"network/{day}/") or name in (
                f"raw/events/{day}.parquet",
                f"raw/chains/{day}.parquet",
            ):
                sources[name] = old / name
        metadata["networks"][day] = evaluated["metadata"]["networks"][day]
    if "stops.parquet" in evaluated["files"]:
        sources["stops.parquet"] = old / "stops.parquet"
    output = create_snapshot(root, "corridor-inputs", metadata, {}, sources)
    if calibration_identity(verify_snapshot(output)) != calibration_identity(source):
        raise ValueError("Przygotowanie oceny zmieniło dane treningowe")
    config = ROOT / "configs/experiments/scheduled-start-v2/corridor.yaml"
    config.parent.mkdir(parents=True, exist_ok=True)
    content = yaml.safe_dump(
        {
            "experiment": {
                "model_revision": "scheduled-start-v2",
                "reference_run_sha256": sha256(previous),
                "evaluation_snapshot_sha256": sha256(output / "snapshot.json"),
            },
            "validation": protocol,
        },
        sort_keys=False,
    )
    if config.exists() and config.read_text() != content:
        raise ValueError("Zmieniony protokół: wybierz nową wersję")
    config.write_text(content)
    load_protocol(config)
    print("Validation snapshot", sha256(output / "snapshot.json"), flush=True)


if __name__ == "__main__":
    main()
