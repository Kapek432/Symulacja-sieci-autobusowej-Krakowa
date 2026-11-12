"""Odświeża oba pokazy 179 bez zmiany ich geometrii i ścieżek scen."""

import argparse
import json
import shutil
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.sim.network import build_network
from krakbus.sim.run import simulate
from krakbus.viz.des_replay import build_positions, write_replay
from krakbus.viz.scenario_demo import simulate_demo_pair


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    registry = ROOT / "configs/calib/scheduled-start-v2"
    verify_snapshot(registry)
    cfg, _ = ModelRegistry.load(registry).resolve(["179"])
    cfg = replace(cfg, boundary="delta")
    if cfg.model.not_before_schedule is not True or cfg.model.min_travel_s != 1:
        raise ValueError("Pokaz wymaga nowego rejestru z czekaniem")
    base = ROOT / "unity/Assets/StreamingAssets/data"
    output = ROOT / "data/processed/scheduled-start-refit-v1/unity"
    files = {}
    for folder, day in [
        ("des_179", "2026-10-14"),
        ("des_179_fit_20261027", "2026-10-26"),
    ]:
        source = base / folder
        network_path = source / "network.json"
        network = json.loads(network_path.read_text())
        feed = load_config().data.raw_dir / "static" / network["meta"]["gtfs"]
        with tempfile.TemporaryDirectory() as temporary:
            (Path(temporary) / feed.name).symlink_to(feed.resolve())
            schedule = load_schedule(Path(temporary))
            net = build_network(
                index_schedule(schedule), day, load_config().data.timezone
            )
        if folder == "des_179":
            pairs = simulate_demo_pair(
                net,
                cfg,
                ["179"],
                [SegmentShock("10560", "11248", 25200, 27000, 120)],
                0,
            )
            names = {
                key: f"{day}_179_demo_{key}_simpy_s0_replay_179"
                for key in ["base", "plus120"]
            }
        else:
            pairs = {
                "base": simulate(
                    net, cfg, ["179"], "179_scheduled_start_v2", 0, "simpy", None
                )
            }
            names = {"base": f"{day}_179_fit_20261027_simpy_s0_replay_179"}
        dest = output / folder
        dest.mkdir(exist_ok=True, parents=True)
        for key, (events, meta) in pairs.items():
            first = (
                events.sort_values("stop_sequence")
                .groupby("trip_id", sort=False)
                .first()
            )
            if (
                not np.isfinite(events[["arr_ts", "dep_ts"]]).all().all()
                or first.dep_delay_s.lt(0).any()
            ):
                raise ValueError("Niepoprawny czas lub przedwczesny start 179")
            meta.update(gtfs_versions=[feed.name])
            rows, replay = build_positions(events, network, meta)
            if (
                replay["accepted_trips"] != replay["input_trips"]
                or replay["diagnostics"]["invalid_trips"]
            ):
                raise ValueError("Niekompletny replay 179")
            replay.update(
                registry_sha256=sha256(registry / "snapshot.json"),
                network_sha256=sha256(network_path),
                gtfs_sha256=sha256(feed),
                n_early_starts=0,
            )
            path = write_replay(rows, replay, dest, names[key])
            for artifact in (path, path.with_suffix(".meta.json")):
                if args.publish:
                    shutil.copyfile(artifact, source / artifact.name)
                files[str(artifact.relative_to(ROOT))] = sha256(artifact)
            print(folder, key, replay["accepted_trips"], "trips", flush=True)
    (output / "179-exports.json").write_text(
        json.dumps(
            {
                "registry_sha256": sha256(registry / "snapshot.json"),
                "files": files,
                "n_early_starts": 0,
                "published": args.publish,
            },
            indent=2,
        )
        + "\n"
    )


if __name__ == "__main__":
    main()
