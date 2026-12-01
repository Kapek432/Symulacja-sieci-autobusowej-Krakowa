"""Sprawdza zakres równoważności korekty początkowego postoju w zapisanych danych."""

import json
import sys
import tempfile
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.config import ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network


def main():
    sys.path.insert(0, str(ROOT / "tools/network_experiments"))
    from evaluate_shared_ablation import _read_day

    root = ROOT / "data/processed/scheduled-start-refit-v1"
    records = []

    def check(label, trips, stops):
        first = trips.row_start.to_numpy(int)
        dwell = (stops.dep_s - stops.arr_s).to_numpy()[first]
        records.append(
            {
                "source": label,
                "trips": len(trips),
                "nonzero_initial_dwell": int((dwell != 0).sum()),
                "max_initial_dwell_s": float(dwell.max()),
            }
        )

    for name in ["training", "corridor-inputs"]:
        source = root / name
        manifest = verify_snapshot(source)
        for day in manifest["metadata"]["networks"]:
            net = load_network(source, day)
            check(f"{name}/{day}", net.trips, net.stop_times)
    spec = json.loads((root / "evaluation-spec/city-evaluation.json").read_text())
    extra = json.loads((ROOT / "configs/experiments/starts-301.json").read_text())[
        "days"
    ]
    for day, source in (spec["held_out"] | extra).items():
        net, _, _ = _read_day(
            load_config().data.raw_dir / "static",
            ROOT / "data/processed/m6-20261107-v1",
            day,
            source,
        )
        check(f"held-out/{day}", net.trips, net.stop_times)
    network = (
        ROOT / "unity/Assets/StreamingAssets/data/des_179_fit_20261027/network.json"
    )
    feed_name = json.loads(network.read_text())["meta"]["gtfs"]
    with tempfile.TemporaryDirectory() as temporary:
        feed = load_config().data.raw_dir / "static" / feed_name
        (Path(temporary) / feed_name).symlink_to(feed.resolve())
        net = build_network(
            index_schedule(load_schedule(Path(temporary))),
            "2026-10-26",
            "Europe/Warsaw",
        )
        check("replay/2026-10-26", net.trips, net.stop_times)
    plans = root / "new-line-full-v1/partitions/plans"
    verify_snapshot(plans)
    for path in sorted(plans.glob("*-trips.parquet")):
        stops = pd.read_parquet(
            path.with_name(path.name.replace("-trips.parquet", "-stops.parquet"))
        )
        check("new-line/" + path.stem, pd.read_parquet(path), stops)
    payload = {
        "training_snapshot_sha256": sha256(root / "training/snapshot.json"),
        "source_manifests_sha256": {
            name: sha256(root / name)
            for name in [
                "training/snapshot.json",
                "corridor-inputs/snapshot.json",
                "evaluation-spec/snapshot.json",
                "new-line-full-v1/partitions/plans/snapshot.json",
            ]
        },
        "extra_evaluation_protocol_sha256": sha256(
            ROOT / "configs/experiments/starts-301.json"
        ),
        "records": records,
        "all_initial_dwells_zero": all(
            r["nonzero_initial_dwell"] == 0 for r in records
        ),
    }
    (ROOT / "docs/benchmarks/scheduled-refit-initial-dwell.json").write_text(
        json.dumps(payload, indent=2) + "\n"
    )
    if not payload["all_initial_dwells_zero"]:
        raise ValueError(
            "Korekta postoju może zmieniać istniejące wyniki; sprawdź listę źródeł"
        )
    print("Zero initial dwell in", len(records), "network snapshots", flush=True)


if __name__ == "__main__":
    main()
