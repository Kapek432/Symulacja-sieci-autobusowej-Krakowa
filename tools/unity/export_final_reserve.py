"""Odtwarza końcowe decyzje rezerwy; jej dalsza planowa jazda jest tylko ilustracją."""

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from export_final_demo import DAY, SEED, export_events

from krakbus.calib.context import CalibrationContext
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition
from krakbus.viz.des_replay import write_replay

sys.path.insert(0, str(ROOT / "tools/calibration"))
from run_final_reserve_bus import evaluate, helper


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    root = ROOT / "data/processed/final-v1"
    run = root / "scenario-reserve-bus"
    key = f"{DAY}-s{SEED}"
    if not completed_partition(run, key):
        raise ValueError("brak końcowych decyzji rezerwy")
    verify_snapshot(root / "selected-model")
    identity = json.loads((run / "run.json").read_text())["identity"]
    spec = identity["incident"]
    shock = SegmentShock(
        spec["from_stop"], spec["to_stop"], *spec["window_s"], spec["dose_s"]
    )
    net = build_network(
        index_schedule(load_schedule(root / "raw-inputs/static")), DAY, "Europe/Warsaw"
    )
    cfg, _ = ModelRegistry.load(root / "selected-model/models").resolve(
        sorted(net.trips.route_id.unique())
    )
    model = cfg.model
    selected = select_trips(net, None)
    noise = draw_noise(net, model, CalibrationContext.day_seed(SEED, DAY))
    starts = chronological_boundary(net, selected, noise, model, None)
    delay = run_chronological(
        net, selected, apply_shocks(noise, net, model, (shock,)), model, starts
    )
    services = helper._services(net, shock_exposure(net, (shock,)).trip_id.unique())
    pairs, forecasts = evaluate(net, model, delay, services, SEED)
    frozen = run / "partitions" / key
    pd.testing.assert_frame_equal(
        pd.DataFrame(pairs),
        pd.read_parquet(frozen / "pairs.parquet"),
        check_dtype=False,
        atol=1e-6,
        rtol=0,
    )
    pd.testing.assert_frame_equal(
        pd.DataFrame(forecasts),
        pd.read_parquet(frozen / "forecasts.parquet"),
        check_dtype=False,
        atol=1e-6,
        rtol=0,
    )
    forecasts = pd.DataFrame(forecasts).set_index("route")
    pairs = pd.DataFrame(pairs).loc[lambda x: x.reaction_min.eq(2)].set_index("policy")
    events = to_events(net, selected, delay, "final-reserve-control", SEED)
    first = net.trips.row_start.to_numpy(int)
    actual = net.stop_times.dep_s.to_numpy(float) + delay
    regular = {
        r: np.sort(actual[first[positions]]) for r, positions in services.items()
    }
    base = events.loc[
        events.trip_id.isin(net.trips.index[np.concatenate(list(services.values()))])
    ]
    source = root / "unity-demo-v1/network.json"
    network = json.loads(source.read_text())
    output = root / "unity-reserve-v1"
    output.mkdir()
    shutil.copyfile(source, output / "network.json")
    epoch = net.day_start
    launch = helper.DECISION + 120
    demo = {"stopId": helper.ORIGIN, "reserveId": "rezerwa", "scenarios": []}
    for policy in ("control", "delay", "gap"):
        route = pairs.loc[policy, "route"]
        route = str(route) if pd.notna(route) and route else None
        combined = base.copy()
        if route:
            template = events.loc[
                events.trip_id.eq(forecasts.loc[route, "trip"])
            ].copy()
            plan_start = float(template.dep_s.iloc[0])
            # To nie wynik DES jazdy rezerwy. Badana interwencja kończy się dodatkowym odjazdem.
            template["arr_ts"] = (
                epoch + launch + template.arr_s.clip(lower=plan_start) - plan_start
            )
            template["dep_ts"] = epoch + launch + template.dep_s - plan_start
            template[["arr_delay_s", "dep_delay_s"]] = 0.0
            template[["trip_id", "vehicle_id"]] = "rezerwa"
            combined = pd.concat([combined, template], ignore_index=True)
        rows, meta = export_events(
            combined,
            network,
            model,
            output,
            policy,
            {
                "selected_model_sha256": sha256(root / "selected-model/snapshot.json"),
                "scenario_partition_sha256": sha256(frozen / "snapshot.json"),
                "network_sha256": sha256(source),
                "reserve_motion": "illustrative_schedule_only_not_validated_DES_trajectory",
            },
            family="reserve-decision",
            step=10,
        )
        rows = rows.loc[rows.t.between(epoch + helper.DECISION - 600, epoch + 64800)]
        meta.update(
            t_min=float(rows.t.min()),
            t_max=float(rows.t.max()),
            rows=len(rows),
            vehicles=int(rows.vehicle_id.nunique()),
        )
        write_replay(rows, meta, output, policy)
        demo["scenarios"].append(
            {
                "file": f"final_v1_reserve/{policy}.jsonl",
                "worstGapSeconds": round(float(pairs.loc[policy, "worst_gap_s"])),
                "lines": [
                    {
                        "route": r,
                        "departures": sorted(
                            [
                                float(epoch + t)
                                for t in times
                                if helper.DECISION - 2400 <= t <= 64800
                            ]
                            + ([float(epoch + launch)] if r == route else [])
                        ),
                    }
                    for r, times in regular.items()
                ],
            }
        )
    (output / "departures.json").write_text(json.dumps(demo, indent=2) + "\n")
    shutil.copyfile(Path(__file__), output / "producer.py")
    manifest = {
        "service_date": DAY,
        "seed": SEED,
        "producer_sha256": sha256(Path(__file__)),
        "files": {p.name: sha256(p) for p in sorted(output.iterdir())},
        "reserve_motion": "Planowa ilustracja jazdy, ocena obejmuje tylko dodatkowy odjazd.",
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    if args.publish:
        shutil.copytree(
            output, ROOT / "unity/Assets/StreamingAssets/data/final_v1_reserve"
        )


if __name__ == "__main__":
    main()
