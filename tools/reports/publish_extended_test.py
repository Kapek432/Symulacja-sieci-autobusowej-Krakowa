"""Publikuje przeliczone analizy TEST do osobnego katalogu przed redakcją raportu."""

import argparse
import csv
import importlib
import json
from pathlib import Path

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.validation.artifacts import completed_partition

SOURCES = {
    "test": "comparison-test",
    "chronology_audit": "chronology-audit-v1",
    "propagation": "gps-propagation-test",
    "spatial": "comparison-spatial-test",
    "distributions": "comparison-distributions-test-v2",
    "shared": "comparison-shared-test-v2",
    "detailed": "comparison-detailed-test-v1",
    "disruptions": "scenario-disruptions",
    "rankings": "scenario-disruptions",
    "buffer_301": "scenario-buffer-301",
    "reserve_bus": "scenario-reserve-bus",
    "arena": "scenario-arena-full",
}
ANALYSES = (*SOURCES, "coverage")


def publish_coverage(source, destination):
    """Publikuje kwalifikację dób, identyfikację źródeł i audyt próby Areny."""
    cohort = source / "cohort-inputs"
    cohorts = verify_snapshot(cohort)["metadata"]["cohorts"]
    raw = source / "raw-inputs"
    verify_snapshot(raw)
    run_file = source / "comparison-test/run.json"
    test = json.loads(run_file.read_text())["identity"]
    days = cohorts["test"]
    if (
        test["cohorts"] != sha256(cohort / "snapshot.json")
        or test["raw"] != sha256(raw / "snapshot.json")
        or set(test["days"]) != set(days + cohorts["special_test"])
    ):
        raise ValueError("rozbieżność między oceną TEST a zakresem źródeł")
    audit = source / "scenario-gtfs-audit"
    if verify_snapshot(audit)["metadata"]["raw_sha256"] != test["raw"]:
        raise ValueError("audyt scenariuszy korzysta z innych rozkładów")
    smoke = source / "scenario-arena-smoke"
    checks = json.loads((smoke / "checks.json").read_text())
    smoke_run = json.loads((smoke / "run.json").read_text())["identity"]
    expected = {
        key for day in days for key in [f"plans-{day}", f"{day}-s{test['seeds'][0]}"]
    }
    if (
        not checks.get("complete")
        or smoke_run["mode"] != "smoke"
        or smoke_run["days"] != days
        or smoke_run["seeds"] != test["seeds"]
        or smoke_run["raw"] != test["raw"]
        or smoke_run["cohorts"] != test["cohorts"]
        or smoke_run["model"] != test["model_selection_sha256"]
        or checks["original_trajectory_max_error_s"] > 1e-6
        or set(checks["partitions"]) != expected
        or checks["run_sha256"] != sha256(smoke / "run.json")
        or any(not completed_partition(smoke, key) for key in expected)
    ):
        raise ValueError("brak kompletnej próby technicznej Areny")
    with (cohort / "extension/qualification.csv").open(newline="") as stream:
        qualification = list(csv.DictReader(stream))
    summary = {
        "ordinary_test": days,
        "special_test": cohorts["special_test"],
        "intake_qualification": qualification,
        "test_run_sha256": sha256(run_file),
        "raw_sha256": test["raw"],
        "cohorts_sha256": test["cohorts"],
        "base_test_sha256": test["base_test_sha256"],
        "reused_partitions": test["reused_partitions"],
        "scenario_gtfs_audit_sha256": sha256(audit / "snapshot.json"),
        "arena_smoke": {
            "simulations": len(days) * 13,
            "days": days,
            "seed": test["seeds"][0],
            "checks_sha256": sha256(smoke / "checks.json"),
            "preparation_sha256": smoke_run["preparation"],
            "original_trajectory_max_error_s": checks[
                "original_trajectory_max_error_s"
            ],
        },
    }
    (destination / "docs/benchmarks/final-v1/test-extension-coverage.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n"
    )


def publish(root, destination, analyses):
    """Weryfikuje i publikuje wybrane agregaty bez podmieniania raportu w repo."""
    source = destination / "data/processed" / root.name
    source.parent.mkdir(parents=True, exist_ok=True)
    if not source.exists():
        source.symlink_to(root, target_is_directory=True)
    if source.resolve() != root:
        raise ValueError("katalog publikacji wskazuje inne źródła")
    for folder in ("results", "benchmarks/final-v1", "figures/final-v1"):
        (destination / "docs" / folder).mkdir(parents=True, exist_ok=True)
    for name in analyses:
        if name == "coverage":
            publish_coverage(source, destination)
            print(f"Zapisano publikację: {name}", flush=True)
            continue
        mod = importlib.import_module("publish_final_" + name)
        origin = mod.ROOT
        mod.ROOT = destination
        try:
            part = source / SOURCES[name]
            if name == "test":
                mod.publish(part, ROOT / "configs/final/v1/selected-model.yaml")
            elif name == "chronology_audit":
                mod.publish(source, part)
            elif name == "rankings":
                mod.run(source)
            else:
                mod.publish(part)
        finally:
            mod.ROOT = origin
        print(f"Zapisano publikację: {name}", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--analyses", nargs="+", choices=ANALYSES, default=list(ANALYSES)
    )
    args = parser.parse_args()
    if args.out.resolve() == ROOT:
        parser.error("--out musi wskazywać katalog przeglądu publikacji")
    publish(args.root.resolve(), args.out.resolve(), args.analyses)
