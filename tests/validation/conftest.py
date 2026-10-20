from dataclasses import asdict, replace

import pandas as pd
import pytest
import yaml

from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.snapshot import create_snapshot, verify_snapshot
from krakbus.calib.summary import Settings
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.sim.params import SimConfig
from krakbus.sim.run import simulate
from tests.sim.conftest import DATE, TRIPS, TZ, make_schedule, zero_model


@pytest.fixture
def workspace(tmp_path):
    registry = tmp_path / "registry"
    registry.mkdir()
    cfg = SimConfig({"city": None}, zero_model(), "delta", 0)
    sim = asdict(cfg)
    sim["periods"] = sim["model"].pop("periods")
    sim_path = tmp_path / "sim.yaml"
    sim_path.write_text(yaml.safe_dump(sim))
    networks = {}
    tables = {
        "stops.parquet": pd.DataFrame(
            {
                "stop_id": ["s1", "s2", "s3", "s4", "x1", "x2"],
                "stop_lat": [50.06] * 6,
                "stop_lon": [19.92, 19.93, 19.94, 19.95, 19.96, 19.97],
                "stop_name": ["s1", "s2", "s3", "s4", "x1", "x2"],
            }
        )
    }
    dates = ["2026-10-13", DATE]
    for date in dates:
        net = build_network(index_schedule(make_schedule(TRIPS)), DATE, TZ)
        net = replace(net, service_date=date)
        networks[date] = {"day_start": net.day_start}
        for name, frame in {
            "trips": net.trips.reset_index(),
            "stop_times": net.stop_times,
            "segments": net.segments.reset_index(),
        }.items():
            tables[f"network/{date}/{name}.parquet"] = frame
        ev, _ = simulate(net, cfg, None, "fixture", 0, "fast", None)
        tables[f"raw/events/{date}.parquet"] = ev.assign(arr_good=True, dep_good=True)
        tables[f"raw/chains/{date}.parquet"] = pd.DataFrame(
            columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
        )
    snapshot = create_snapshot(
        tmp_path,
        "snapshot",
        {
            "split": {"calib": dates[:1], "valid": dates[1:], "excluded": []},
            "networks": networks,
            "routes": ["A", "B"],
            "config": {"data": {"timezone": TZ}},
            "settings": asdict(Settings(min_n=1)),
        },
        tables,
        {"sim.yaml": sim_path},
    )
    sim["calibration"] = {
        "training_routes": ["A", "B"],
        "excluded_routes": ["X"],
        "calibration_identity": calibration_identity(verify_snapshot(snapshot)),
    }
    (registry / "global.yaml").write_text(yaml.safe_dump(sim))
    local = {k: sim["model"][k] for k in ("drift_s_per_min", "eta", "loop")}
    (registry / "groups.yaml").write_text(
        yaml.safe_dump(
            {
                "schema_version": 1,
                "grouping": {
                    "training_routes": ["A", "B"],
                    "excluded_routes": ["X"],
                    "assignments": {"A": "pooled", "B": "pooled"},
                },
                "groups": {"pooled": local},
            }
        )
    )
    config = tmp_path / "config.yaml"
    config.write_text(
        yaml.safe_dump(
            {
                "validation": {
                    "seeds": [1, 2],
                    "bootstrap_seed": 1421,
                    "bootstrap_resamples": 1000,
                    "confidence": 0.95,
                    "min_n": 10,
                    "min_training_n": 30,
                    "window_s": 7200,
                    "coverage_target": 0.5,
                    "workers": 1,
                    "routes": ["A", "Z"],
                    "cohorts": {"valid": [DATE]},
                    "variants": ["m3"],
                    "model_mode": "temporal_route",
                    "calibration_days": ["2026-10-13"],
                    "excluded_routes": ["X"],
                }
            }
        )
    )
    return snapshot, registry, config


def amended_snapshot(snapshot, output, *, change_metadata=None, change_table=None):
    record = verify_snapshot(snapshot)
    metadata = record["metadata"]
    if change_metadata:
        change_metadata(metadata)
    tables, sources = {}, {}
    for name in record["files"]:
        if name.endswith(".parquet"):
            tables[name] = pd.read_parquet(snapshot / name)
            if change_table:
                tables[name] = change_table(name, tables[name])
        else:
            sources[name] = snapshot / name
    return create_snapshot(output.parent, output.name, metadata, tables, sources)
