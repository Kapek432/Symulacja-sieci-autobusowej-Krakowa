"""Sprawdza końcowe liczniki i postoje Unity względem źródeł oraz wspólnych zdarzeń."""

import argparse
import importlib.util
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.ingest.raw import PartitionCache, list_partitions, window_dates
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network

logger = logging.getLogger(__name__)
GAP_S = 120
DAY = "2026-11-09"
SOURCES = {"gps": "gps-city.jsonl", "des": "des-city.jsonl"}
KEY = ["trip_id", "stop_sequence", "stop_id"]


def count_recent(reports, times):
    """Liczy unikalne pojazdy z veh_ts w domkniętym oknie [t-120,t], bez przyszłości."""
    delta = np.zeros(len(times) + 1, dtype=int)
    for _, vehicle in reports.groupby("vehicle_id", sort=False):
        seconds = np.sort(vehicle.veh_ts.unique().astype("int64"))
        split = np.flatnonzero(np.diff(seconds) > GAP_S + 1) + 1
        lo = np.searchsorted(times, seconds[np.r_[0, split]], side="left")
        hi = np.searchsorted(
            times, seconds[np.r_[split - 1, len(seconds) - 1]] + GAP_S, side="right"
        )
        np.add.at(delta, lo, 1)
        np.add.at(delta, hi, -1)
    return delta.cumsum()[:-1]


def count_tracks(path, times):
    """Odtwarza VehicleTrack.Sample strumieniowo; równość granicy luki jest dozwolona."""
    fields = ["sample", "gap", "hidden", "outside", "raw_run", "raw_layover"]
    totals = np.zeros((len(fields), len(times)), dtype=np.int64)
    carry = pd.DataFrame()
    seen = set()

    def add(vehicle, rows):
        if vehicle in seen:
            raise ValueError("trajektorie nie są ułożone ciągle według pojazdu")
        seen.add(vehicle)
        rows = rows.sort_values("t", kind="stable")
        stamps = rows.t.to_numpy(float)
        flags = (
            rows.visible.to_numpy(bool)
            if "visible" in rows
            else np.ones(len(rows), bool)
        )
        layovers = (
            rows.layover.to_numpy(bool)
            if "layover" in rows
            else np.zeros(len(rows), bool)
        )
        left = np.searchsorted(stamps, times, side="right") - 1
        outside = (left < 0) | (times > stamps[-1])
        left = np.maximum(left, 0)
        hidden = ~outside & ~flags[left]
        gap = (
            ~outside
            & ~hidden
            & (stamps[np.minimum(left + 1, len(stamps) - 1)] - stamps[left] > GAP_S)
        )
        sampled = ~(outside | hidden | gap)
        totals[:] += [
            sampled,
            gap,
            hidden,
            outside,
            sampled & ~layovers[left],
            sampled & layovers[left],
        ]

    for chunk in pd.read_json(
        path, lines=True, chunksize=50000, precise_float=True, dtype={"vehicle_id": str}
    ):
        chunk = pd.concat([carry, chunk], ignore_index=True)
        last = chunk.vehicle_id.iloc[-1]
        carry = chunk.loc[chunk.vehicle_id.eq(last)]
        for vehicle, rows in chunk.loc[chunk.vehicle_id.ne(last)].groupby(
            "vehicle_id", sort=False
        ):
            add(vehicle, rows)
    for vehicle, rows in carry.groupby("vehicle_id", sort=False):
        add(vehicle, rows)
    result = pd.DataFrame(totals.T, columns=fields)
    result.attrs["vehicles"] = len(seen)
    return result


def pair_events(observed, simulated):
    """Porównuje sąsiednie odcinki i wewnętrzne postoje; odrzuca niejednoznaczne epizody."""
    plan = simulated.sort_values(["trip_id", "stop_sequence"])
    duplicates = observed.duplicated(KEY, keep=False)
    obs = observed.loc[~duplicates]
    paired = plan.merge(
        obs, on=KEY, how="left", suffixes=("_des", "_gps"), validate="one_to_one"
    )
    nxt = paired.shift(-1)
    has_leg = paired.trip_id.eq(nxt.trip_id)
    same_vehicle = paired.vehicle_id_gps.notna() & paired.vehicle_id_gps.eq(
        nxt.vehicle_id_gps
    )
    travel_gps = nxt.arr_ts_gps - paired.dep_ts_gps
    travel_des = nxt.arr_ts_des - paired.dep_ts_des
    travel_ok = (
        has_leg
        & same_vehicle
        & paired.dep_good.eq(True)
        & nxt.arr_good.eq(True)
        & travel_gps.gt(0)
    )
    interior = has_leg & paired.trip_id.eq(paired.trip_id.shift())
    dwell_gps = paired.dep_ts_gps - paired.arr_ts_gps
    dwell_des = paired.dep_ts_des - paired.arr_ts_des
    good_dwell = interior & paired.arr_good.eq(True) & paired.dep_good.eq(True)
    negative_dwell = good_dwell & dwell_gps.lt(0)
    dwell_ok = good_dwell & dwell_gps.ge(0)
    result = {
        "ambiguous_observed_stop_keys": int(
            observed.loc[duplicates, KEY].drop_duplicates().shape[0]
        ),
        "negative_interior_dwell": int(negative_dwell.sum()),
        "simulated_trips": int(plan.trip_id.nunique()),
    }
    for kind, mask, eligible, gps, des in [
        ("travel", travel_ok, has_leg, travel_gps, travel_des),
        ("dwell", dwell_ok, interior, dwell_gps, dwell_des),
    ]:
        residual = (des - gps)[mask]
        result[kind] = {
            "eligible": int(eligible.sum()),
            "paired": int(mask.sum()),
            "trips": int(paired.loc[mask, "trip_id"].nunique()),
            "gps_median_s": float(gps[mask].median()) if mask.any() else None,
            "des_median_s": float(des[mask].median()) if mask.any() else None,
            "signed_median_s": float(residual.median()) if mask.any() else None,
            "mae_s": float(residual.abs().mean()) if mask.any() else None,
            "p90_abs_s": float(residual.abs().quantile(0.9)) if mask.any() else None,
        }
    return result


def raw_counts(root, net, schedule, metadata, times):
    """Rozdziela dostępność raportu, zakres linii, dopasowanie i właściwą dobę obsługi."""
    spec = importlib.util.spec_from_file_location(
        "final_gps", ROOT / "tools/unity/export_gps_positions.py"
    )
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
    columns = [
        "vehicle_id",
        "trip_id",
        "route_id",
        "veh_ts",
        "lat",
        "lon",
        "bearing",
        "current_stop_sequence",
        "current_status",
    ]
    cache = PartitionCache(
        list_partitions(root / "raw-inputs/vehicle_positions"), columns
    )
    vp = cache.window(window_dates(DAY))
    vp = vp.loc[vp.veh_ts.between(times[0] - GAP_S, times[-1]) & vp.vehicle_id.notna()]
    scoped = vp.loc[vp.route_id.isin(metadata["routes"])]
    ready = vp.dropna(
        subset=["vehicle_id", "trip_id", "lat", "lon", "veh_ts"]
    ).drop_duplicates(["vehicle_id", "veh_ts"])
    ready = ready.loc[
        ready.route_id.isin(metadata["routes"])
        & ready.veh_ts.ge(net.day_start)
        & ready.veh_ts.lt(net.day_start + float(net.stop_times.dep_s.max()) + 7200)
    ].reset_index(drop=True)
    st = net.stop_times.merge(schedule.stops, on="stop_id", how="left")
    st = st[["trip_id", "stop_sequence", "arr_s", "dep_s", "stop_lat", "stop_lon"]]
    st[["stop_lat", "stop_lon"]] = st[["stop_lat", "stop_lon"]].astype(float)
    joined = helper.build(ready, st)
    stages = {
        "gps_reported_120s": vp,
        "gps_scope_120s": scoped,
        "gps_eligible_120s": ready,
        "gps_schedule_120s": ready.loc[joined.service_date.notna()],
        "gps_service_day_120s": ready.loc[joined.service_date.eq(DAY)],
    }
    return pd.DataFrame({k: count_recent(v, times) for k, v in stages.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--unity",
        type=Path,
        default=ROOT / "data/processed/final-v1/replay-audit-inputs/unity-counts.csv",
    )
    args = parser.parse_args()
    setup_logging()
    root = args.root
    output = root / "replay-count-audit-v1"
    if output.exists():
        verify_snapshot(output)
        logger.info("Gotowy audyt jest niezmienny: %s", output)
        return
    verify_snapshot(root / "raw-inputs")
    bundle = ROOT / "unity/Assets/StreamingAssets/data/final_v1"
    manifest = json.loads((bundle / "manifest.json").read_text())
    for name, checksum in manifest["files"].items():
        if sha256(bundle / name) != checksum:
            raise ValueError("zmieniona paczka Unity: " + name)
    metadata = {
        key: json.loads((bundle / name).with_suffix(".meta.json").read_text())
        for key, name in SOURCES.items()
    }
    if any(m["service_date"] != DAY for m in metadata.values()):
        raise ValueError("inna doba pokazu")
    unity = pd.read_csv(args.unity).sort_values("t").reset_index(drop=True)
    times = unity.t.to_numpy(np.int64)
    start = max(m["t_min"] for m in metadata.values())
    end = min(m["t_max"] for m in metadata.values())
    grid = np.arange(int(np.ceil(start / 60)) * 60, int(end) + 1, 60)
    if unity.t.duplicated().any() or not np.array_equal(times[times % 60 == 0], grid):
        raise ValueError("brak pełnej wspólnej osi minutowej")
    counts = unity.copy()
    vehicles = {}
    for source, name in SOURCES.items():
        track = count_tracks(bundle / name, times)
        vehicles[source] = track.attrs["vehicles"]
        for field in ("sample", "raw_run", "raw_layover"):
            np.testing.assert_array_equal(track[field], unity[f"{source}_{field}"])
        for field in ("gap", "hidden", "outside"):
            counts[f"{source}_{field}"] = track[field]
        visible = unity[f"{source}_run"] + unity[f"{source}_layover"]
        np.testing.assert_array_equal(
            visible, unity[f"{source}_sample"] - unity[f"{source}_terrain"]
        )
        actual = unity[f"{source}_unity"]
        if actual.notna().sum() < 3:
            raise ValueError("za mało rzeczywistych kontroli floty")
        np.testing.assert_array_equal(actual.dropna(), visible.loc[actual.notna()])
        counts[f"{source}_visible"] = visible
    schedule = load_schedule(root / "raw-inputs/static")
    net = build_network(index_schedule(schedule), DAY, "Europe/Warsaw")
    counts = counts.join(raw_counts(root, net, schedule, metadata["des"], times))
    sim = (
        root
        / "comparison-detailed-test-v1/partitions"
        / DAY
        / "example-m3-events.parquet"
    )
    observed = root / "cohort-inputs/events" / (DAY + ".parquet")
    pairs = pair_events(pd.read_parquet(observed), pd.read_parquet(sim))
    sources = {
        "unity-counts.csv": args.unity,
        "bundle-manifest.json": bundle / "manifest.json",
        "observed-snapshot.json": root / "cohort-inputs/snapshot.json",
        "simulated-events.parquet": sim,
        "producer.py": Path(__file__),
        "sampler.cs": ROOT / "tools/unity/sample_final_counts.cs",
    }
    for path in [
        "unity/Assets/Scripts/Core/VehicleTrack.cs",
        "unity/Assets/Scripts/Runtime/BusFleet.cs",
        "unity/Assets/Scripts/Core/CitySurface.cs",
    ]:
        sources["runtime/" + Path(path).name] = ROOT / path
    summary = {
        "service_date": DAY,
        "seed": 60101,
        "example_local": "12:00:00",
        "minute_points": len(grid),
        "unity_fleet_checks": int(unity.gps_unity.notna().sum()),
        "vehicles": vehicles,
        "inputs_sha256": {k: sha256(p) for k, p in sources.items()},
        "paired_stop_events": pairs,
        "frozen_map_coverage": True,
        "not_a_vehicle_identity_matching": True,
    }
    create_snapshot(root, output.name, summary, {"counts.parquet": counts}, sources)
    logger.info("Audyt ukończony: %s", output)


if __name__ == "__main__":
    main()
