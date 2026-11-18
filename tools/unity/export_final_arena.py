"""Odtwarza pierwszą końcową replikację nowej linii i sprawdza miary względem serii."""

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from export_final_demo import DAY, SEED, export_events
from export_s6_demo import _network

from krakbus.calib.context import CalibrationContext
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.new_line_audit import audit_trajectory
from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.scenarios.new_line_runner import _score, _settings
from krakbus.sim.chronological import run_chronological
from krakbus.sim.network import Network, build_network
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition

sys.path.insert(0, str(ROOT / "tools/calibration"))
from run_final_arena import bundles_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    root = ROOT / "data/processed/final-v1"
    source = root / "scenario-arena-full"
    partition = source / "partitions" / f"{DAY}-s{SEED}"
    plans_folder = source / "partitions" / ("plans-" + DAY)
    if not all(
        completed_partition(source, k) for k in [f"{DAY}-s{SEED}", "plans-" + DAY]
    ):
        raise ValueError("brak końcowej referencji Areny")
    verify_snapshot(root / "selected-model")
    registry = ModelRegistry.load(root / "selected-model/models")
    schedule = load_schedule(root / "raw-inputs/static")
    original = build_network(index_schedule(schedule), DAY, "Europe/Warsaw")
    cfg, origins = registry.resolve(sorted(original.trips.route_id.unique()))
    base = cfg.model
    route = "S6-AGH-ARENA"
    bundles = bundles_for(base, registry, origins, route)
    plans = {}
    for headway in (900, 600, 1200):
        for offer in ("new_line", "strengthening"):
            prefix = plans_folder / f"{DAY}-{offer}-{headway}"
            plans[offer, headway] = Network(
                DAY,
                original.day_start,
                pd.read_parquet(f"{prefix}-trips.parquet").set_index("trip_id"),
                pd.read_parquet(f"{prefix}-stops.parquet"),
                pd.read_parquet(f"{prefix}-segments.parquet").set_index("seg_id"),
            )
    bank_net = max([original, *plans.values()], key=lambda n: len(n.segments))
    horizon = max(
        float(n.stop_times[["arr_s", "dep_s"]].max().max())
        for n in [original, *plans.values()]
    )
    seed = CalibrationContext.day_seed(SEED, DAY)
    noise = draw_noise(original, base, seed)
    bank = extend_base_noise(original, noise, bank_net, base, seed, horizon)
    reference = run_chronological(
        original, np.arange(len(original.trips)), noise, base, {}
    )
    old_keys = pd.MultiIndex.from_frame(
        original.stop_times[["trip_id", "stop_sequence"]]
    )
    street = ROOT / "data/processed/scenarios/s6-street-final-20261105-v1"
    geo = street / "segments-street-v2.geojson"
    if (
        sha256(geo)
        != json.loads((street / "manifest-sha256.json").read_text())[geo.name]
    ):
        raise ValueError("zmieniona geometria trasy")
    network = _network(geo, schedule.stops, route)
    network["meta"]["gtfs"] = "final-v1-arena-design"
    output = root / "unity-arena-v1"
    output.mkdir()
    (output / "network.json").write_text(json.dumps(network, ensure_ascii=False) + "\n")
    settings = _settings(ROOT / "configs/final/v1/calibration.yaml")
    expected = pd.read_parquet(partition / "audit.parquet")
    expected_routes = pd.read_parquet(partition / "routes.parquet")
    model = bundles["frequent"]
    for headway in (900, 1200):
        net = plans["new_line", headway]
        mapped = remap_new_line_noise(
            original, bank, net, model, seed, bank_network=bank_net
        )
        delay = run_chronological(net, np.arange(len(net.trips)), mapped, model, {})
        keys = pd.MultiIndex.from_frame(net.stop_times[["trip_id", "stop_sequence"]])
        positions = keys.get_indexer(old_keys)
        if (positions < 0).any():
            raise ValueError("brak oryginalnych kursów")
        np.testing.assert_allclose(delay[positions], reference, atol=1e-6, rtol=0)
        labels = {
            "day": DAY,
            "seed": SEED,
            "offer": "new_line",
            "headway_s": headway,
            "model": "frequent",
        }
        expected_audit = expected.loc[
            expected[list(labels)].eq(pd.Series(labels)).all(axis=1)
        ].iloc[0]
        audit = audit_trajectory(net, delay, model)
        np.testing.assert_allclose(
            list(audit.values()),
            expected_audit[list(audit)].to_numpy(float),
            atol=1e-6,
            rtol=0,
        )
        _, scores = _score(net, delay, labels, settings)
        frozen = expected_routes.loc[
            expected_routes[list(labels)].eq(pd.Series(labels)).all(axis=1)
        ]
        # Zgodność całej tabeli, także braków relacji i pokrycia okna.
        pd.testing.assert_frame_equal(
            scores.reset_index(drop=True),
            frozen.reset_index(drop=True),
            atol=1e-6,
            rtol=0,
            check_dtype=False,
        )
        events = to_events(net, np.arange(len(net.trips)), delay, "final-arena", SEED)
        events = events.loc[events.route_id.eq(route)]
        export_events(
            events,
            network,
            model,
            output,
            f"arena_{headway}",
            {
                "selected_model_sha256": sha256(root / "selected-model/snapshot.json"),
                "scenario_partition_sha256": sha256(partition / "snapshot.json"),
                "network_sha256": sha256(output / "network.json"),
                "geometry_sha256": sha256(geo),
                "hypothetical": True,
            },
            family="arena-frequency",
            step=5,
        )
    shutil.copyfile(Path(__file__), output / "producer.py")
    manifest = {
        "service_date": DAY,
        "seed": SEED,
        "purpose": "Pierwsza replikacja, nie średnia.",
        "producer_sha256": sha256(Path(__file__)),
        "files": {p.name: sha256(p) for p in sorted(output.iterdir())},
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    if args.publish:
        shutil.copytree(
            output, ROOT / "unity/Assets/StreamingAssets/data/final_v1_arena"
        )


if __name__ == "__main__":
    main()
