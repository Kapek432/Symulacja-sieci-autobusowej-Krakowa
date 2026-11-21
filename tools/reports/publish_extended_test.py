"""Publikuje przeliczone analizy TEST do osobnego katalogu przed redakcją raportu."""

import argparse
import importlib
from pathlib import Path

from krakbus.config import ROOT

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
    parser.add_argument("--analyses", nargs="+", choices=SOURCES, default=list(SOURCES))
    args = parser.parse_args()
    if args.out.resolve() == ROOT:
        parser.error("--out musi wskazywać katalog przeglądu publikacji")
    publish(args.root.resolve(), args.out.resolve(), args.analyses)
