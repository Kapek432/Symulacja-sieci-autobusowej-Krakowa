"""Sprawdza wykonalność kalendarza scenariuszy końcowych na podstawie GTFS."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.shocks import shock_exposure
from krakbus.sim.network import build_network


def check_day(net, shocks, reserve):
    """Wyznacza ekspozycję, chronologię obiegów 301 i ofertę dla rezerwy."""
    trips = net.trips
    exposures = []
    affected = set()
    for location in shocks["locations"]:
        shock = SegmentShock(
            location["from_stop"],
            location["to_stop"],
            *shocks["window_s"],
            shocks["dose_s"],
        )
        hits = shock_exposure(net, (shock,))
        direct = hits.trip_id.unique()
        reached = descendants(trips, direct)
        routes = set(trips.loc[direct, "route_id"].astype(str))
        if location["id"] == "P1":
            affected = routes
        exposures.append(
            {
                "service_date": net.service_date,
                "location": location["id"],
                "passages": len(hits),
                "direct_trips": len(direct),
                "routes": len(routes),
                "reachable_trips": len(reached),
            }
        )
    parent = trips.index.get_indexer(trips.prev_trip)
    if (parent >= np.arange(len(trips))).any():
        raise ValueError("niechronologiczna kolejność kursów w obiegach")
    linked = np.flatnonzero(parent >= 0)
    eligible = (
        trips.route_id.eq("301")
        & trips.start_s.between(*reserve["window_s"], inclusive="left")
    ).to_numpy()
    buffers = []
    for minutes in reserve["buffer_minutes"]:
        shift = np.zeros(len(trips))
        for pos in linked:
            shift[pos] = shift[parent[pos]] + (60 * minutes if eligible[pos] else 0)
        start = trips.start_s.to_numpy() + shift
        end = trips.end_s.to_numpy() + shift
        gaps = start[linked] - end[parent[linked]]
        buffers.append(
            {
                "service_date": net.service_date,
                "minutes": minutes,
                "eligible_301": int(eligible[linked].sum()),
                "shifted_301": int((trips.route_id.eq("301") & (shift > 0)).sum()),
                "shifted_other": int((trips.route_id.ne("301") & (shift > 0)).sum()),
                "negative_layovers": int((gaps < 0).sum()),
                "latest_end_s": float(end.max()),
            }
        )
    first = trips.row_start.to_numpy(int)
    last = first + trips.n_rows.to_numpy(int) - 1
    stops = net.stop_times.stop_id.astype(str).to_numpy()
    terminal = []
    for route, direction, destination in [
        ("124", "1", "11514"),
        ("300", "0", "11470"),
        ("708", "0", "13314"),
    ]:
        offered = trips.route_id.eq(route) & trips.direction_id.astype(str).eq(
            direction
        )
        offered &= (stops[first] == "11321") & (stops[last] == destination)
        terminal.append(
            {
                "service_date": net.service_date,
                "route_id": route,
                "affected_P1": route in affected,
                "services": int(offered.sum()),
                "services_17_18": int(
                    (
                        offered & trips.start_s.between(61200, 64800, inclusive="left")
                    ).sum()
                ),
            }
        )
    return exposures, buffers, terminal


def run(root):
    """Zapisuje niezależną od modeli kontrolę rozkładów SELECT i TEST."""
    raw = root / "raw-inputs"
    verify_snapshot(raw)
    cohort = root / "cohort-inputs/snapshot.json"
    dates = json.loads(cohort.read_text())["metadata"]["cohorts"]
    sources = {
        "cohort.json": cohort,
        "raw.json": raw / "snapshot.json",
        "producer.py": Path(__file__).resolve(),
        "disruptions.json": ROOT
        / "configs/experiments/scheduled-start-v2/disruptions.json",
        "starts-301.json": ROOT / "configs/experiments/starts-301.json",
    }
    shocks = json.loads(sources["disruptions.json"].read_text())
    reserve = json.loads(sources["starts-301.json"].read_text())
    index = index_schedule(load_schedule(raw / "static"))
    groups = [[], [], []]
    for cohort_name in ("selection", "test", "special_test"):
        for day in dates[cohort_name]:
            net = build_network(index, day, "Europe/Warsaw")
            for rows, incoming in zip(
                groups, check_day(net, shocks, reserve), strict=True
            ):
                rows.extend({"cohort": cohort_name, **row} for row in incoming)
    tables = {
        f"{name}.parquet": pd.DataFrame(rows)
        for name, rows in zip(
            ("disruptions", "buffer-301", "reserve-bus"), groups, strict=True
        )
    }
    return create_snapshot(
        root,
        "scenario-gtfs-audit",
        {"inputs": "schedule_only", "raw_sha256": sha256(raw / "snapshot.json")},
        tables,
        sources,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    run(parser.parse_args().root.resolve())
