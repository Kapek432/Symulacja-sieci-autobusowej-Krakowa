"""Ponawia ocenę wspólnych zakłóceń po nowym dopasowaniu DES."""

import json
from pathlib import Path
from types import SimpleNamespace

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT, load_config
from krakbus.validation.artifacts import open_run, runtime_fingerprint


def main():
    import pandas as pd
    from evaluate_scheduled_refit import final_registry
    from evaluate_shared_ablation import _run_day

    root = ROOT / "data/processed/scheduled-start-refit-v1"
    reference = ROOT / "data/processed/m6-20261107-v1"
    graph = (
        ROOT / "data/processed/validation/m4-city-reviewed-v1/partitions/block-graph"
    )
    path = root / "evaluation-spec/city-evaluation.json"
    manifest = json.loads(path.read_text())
    verify_snapshot(graph)
    if sha256(graph / "snapshot.json") != manifest["shared_graph_sha256"]:
        raise ValueError("Inny graf par i centrowania treningowego")
    registry_path, _ = final_registry(root)
    registry = ModelRegistry.load(registry_path)
    out = root / "shared-ablation-v2"
    open_run(
        out,
        {
            "evaluation_sha256": sha256(path),
            "registry_sha256": sha256(registry_path / "snapshot.json"),
            "script_sha256": sha256(Path(__file__)),
            "runtime": runtime_fingerprint(
                ROOT,
                extra_files=("tools/network_experiments/evaluate_shared_ablation.py",),
            ),
            "helper_sha256": sha256(
                Path(__file__).with_name("evaluate_shared_ablation.py")
            ),
            "model_revision": "scheduled-start-v2",
            "arrival_metrics_version": 2,
        },
        resume=True,
    )
    pairs = pd.read_parquet(graph / "external-shared-pairs.parquet")
    centres = pd.read_parquet(graph / "training-centres.parquet")
    settings = SimpleNamespace(
        **{k: manifest[k] for k in ("seeds", "min_n", "window_s")}
    )
    args = SimpleNamespace(
        static=load_config().data.raw_dir / "static", m6=reference, out=out
    )
    for day, source in manifest["held_out"].items():
        _run_day(day, source, args, registry, pairs, centres, settings)


if __name__ == "__main__":
    main()
