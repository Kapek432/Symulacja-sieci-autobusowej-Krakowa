"""Odtwarza ilustracje z zamrożonych tabel bez ponawiania eksperymentów M5."""

import argparse
import json
import shutil
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.bunching_report import _figures
from krakbus.scenarios.cascade_report import _plot_cascades


def main():
    """Sprawdza zapisane źródła i tworzy figury oraz osobny manifest prezentacji."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "docs/figures/scenario-experiments")
    args = parser.parse_args()
    target = args.output
    target.mkdir(parents=True, exist_ok=True)
    scenarios = ROOT / "data/processed/scenarios"
    inputs = {}
    artifacts = {}

    def load(name, tables):
        source = scenarios / name
        run = json.loads((source / "run.json").read_text())
        checks = json.loads((source / "checks.json").read_text())
        if (
            checks["run_sha256"] != sha256(source / "run.json")
            or not checks["full_n_complete"]
        ):
            raise ValueError("nieukończony lub zmieniony eksperyment")
        partition = source / "partitions/analysis-v1"
        verify_snapshot(partition)
        files = [
            source / "run.json",
            source / "checks.json",
            partition / "snapshot.json",
        ]
        files.extend(partition / (table + ".parquet") for table in tables)
        for path in files:
            inputs[str(path.relative_to(ROOT))] = sha256(path)
        artifacts[name] = {"run_sha256": sha256(source / "run.json")}
        return run["identity"], {
            table: pd.read_parquet(partition / (table + ".parquet")) for table in tables
        }

    identity, results = load("m5-cascades-full-v1", ["ccdf"])
    _plot_cascades(results, identity["settings"], identity["mode"], target)
    identity, results = load("m5-bunching-full-v2", ["summary"])
    _figures(results, target, identity)
    copies = {
        "reserve-city.png": scenarios
        / "m5-full-fixed-c4-v2/reports/city_active_per_day-curves.png",
        "bunching-marey.png": scenarios / "m5-bunching-full-v2/reports/demo-marey.png",
        "bunching-marey.gif": scenarios / "m5-bunching-full-v2/reports/demo-marey.gif",
    }
    for name, path in copies.items():
        inputs[str(path.relative_to(ROOT))] = sha256(path)
        shutil.copyfile(path, target / name)
    code = [
        Path(__file__),
        ROOT / "src/krakbus/scenarios/bunching_report.py",
        ROOT / "src/krakbus/scenarios/cascade_report.py",
    ]
    manifest = {
        "purpose": "Presentation-only rendering from saved numeric tables; original experiments unchanged",
        "artifacts": artifacts,
        "inputs": inputs,
        "render_code": {
            str(path.resolve().relative_to(ROOT)): sha256(path) for path in code
        },
        "figures": {
            path.name: sha256(path)
            for path in sorted(target.iterdir())
            if path.suffix in {".png", ".pdf", ".gif"}
        },
    }
    (target / "sources.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n"
    )


if __name__ == "__main__":
    main()
