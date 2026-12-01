"""Eksportuje zamrożoną dobę TEST do scen miasta, 179 i incydentu bez zmiany modelu."""

import argparse
import importlib.util
import json
import logging
import shutil
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shocks import apply_shocks
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition
from krakbus.viz.des_replay import build_positions, write_replay
from krakbus.viz.export_network import build_network as geometry_network
from krakbus.viz.export_network import read_gtfs
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON
from krakbus.viz.polyline import simplify

logger = logging.getLogger(__name__)
DAY = "2026-11-09"  # Pierwsza zwykła doba robocza TEST, nie wybór według błędu.
SEED = 60101  # Pierwsza replikacja, nie najlepsze dopasowanie do GPS.


def validate_events(events):
    """Odrzuca nieskończone czasy, odjazd przed przyjazdem i przedwczesny start."""
    times = events[["arr_ts", "dep_ts"]].to_numpy(float)
    first = events.sort_values("stop_sequence").groupby("trip_id").first()
    if (
        not np.isfinite(times).all()
        or (times[:, 1] < times[:, 0]).any()
        or first.dep_delay_s.lt(0).any()
    ):
        raise ValueError("niepoprawna chronologia eksportu DES")


def sample_gps(gps):
    """Zachowuje oryginalne czasy, granice kursów/luk i jedną próbkę na 30 s."""
    gps = gps.sort_values(["vehicle_id", "t"]).copy()
    vehicle = gps.groupby("vehicle_id", sort=False)
    keep = ~gps.assign(period=gps.t // 30).duplicated(["vehicle_id", "period"])
    for shift in (-1, 1):
        keep |= gps.trip_id.ne(vehicle.trip_id.shift(shift))
        keep |= (gps.t - vehicle.t.shift(shift)).abs().gt(120)
    return gps.loc[keep].copy()


def geometry(schedule, net, static):
    """Łączy geometrie wersji właściwych dla faktycznych kursów zamrożonej doby."""
    trips = schedule.trips.loc[schedule.trips.trip_id.isin(net.trips.index)].copy()
    shapes = []
    for stamp, selected in trips.groupby("gtfs_stamp"):
        archive = static / f"GTFS_KRK_A_{stamp}.zip"
        source = read_gtfs(archive)
        ids = set(selected.shape_id)
        part = source["shapes"].loc[source["shapes"].shape_id.isin(ids)].copy()
        # To samo shape_id w różnych archiwach nie musi oznaczać tej samej geometrii.
        part["shape_id"] = stamp + ":" + part.shape_id
        shapes.append(part)
        mask = trips.gtfs_stamp.eq(stamp)
        trips.loc[mask, "shape_id"] = stamp + ":" + trips.loc[mask, "shape_id"]
    result = geometry_network(
        {
            "trips": trips,
            "stop_times": schedule.stop_times,
            "stops": schedule.stops,
            "shapes": pd.concat(shapes, ignore_index=True),
        },
        sorted(net.trips.route_id.unique()),
        "final-v1-merged",
    )
    for segment in result["segments"]:
        points = np.asarray(segment["points"], float).reshape(-1, 2)
        segment["points"] = simplify(points, 10).ravel().tolist()
    result["meta"]["preview_geometry_tolerance_m"] = 10
    return result


def export_events(
    events,
    network,
    model,
    folder,
    name,
    sources,
    *,
    family,
    step=90,
    day=DAY,
    seed=SEED,
):
    """Zapisuje trajektorie, zachowując czasy i identyfikatory zamrożonej symulacji."""
    validate_events(events)
    folder.mkdir(parents=True, exist_ok=True)
    run = {
        "run_id": f"final-v1-{day}-{name}-s{seed}",
        "service_date": day,
        "seed": seed,
        "scenario_pair_id": f"final-v1:{family}:{sources['selected_model_sha256']}:{sources['network_sha256']}:{day}:{seed}",
        "day_seed": CalibrationContext.day_seed(seed, day),
        "model_variant": model.variant,
        "model": asdict(model),
        "gtfs_versions": [network["meta"]["gtfs"]],
    }
    rows, meta = build_positions(events, network, run, step, "Europe/Warsaw", 100)
    if (
        meta["accepted_trips"] != meta["input_trips"]
        or meta["diagnostics"]["invalid_trips"]
    ):
        raise ValueError("utrata kursów przy eksporcie")
    meta.update(
        sources, scenario_family=family, illustrative_replication=True, n_early_starts=0
    )
    write_replay(rows, meta, folder, name)
    return rows, meta


def export_gps(root, net, schedule, network, folder, sources):
    """Odtwarza GPS z zamrożonych raportów i tego samego scalonego planu co DES."""
    spec = importlib.util.spec_from_file_location(
        "final_raw_replay", ROOT / "tools/unity/export_gps_positions.py"
    )
    raw_export = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(raw_export)
    start = pd.Timestamp(DAY, tz="Europe/Warsaw")
    # Dłuższy zakres doby obsługi obejmuje kursy po północy, nie następną dobę obsługi.
    end = start + pd.Timedelta(seconds=float(net.stop_times.dep_s.max()) + 7200)
    with tempfile.TemporaryDirectory(prefix="final-unity-gps-") as work:
        view = Path(work) / "vehicle_positions"
        view.mkdir()
        for date in pd.date_range(
            start.tz_convert("UTC").floor("D"), end.tz_convert("UTC").ceil("D")
        ):
            source = (
                root
                / "raw-inputs/vehicle_positions"
                / ("date=" + date.strftime("%Y-%m-%d"))
            )
            if source.is_dir():
                (view / source.name).symlink_to(
                    source.resolve(), target_is_directory=True
                )
        gps = raw_export.load_vp(
            Path(work), start, end, sorted(net.trips.route_id.unique())
        )
    st = net.stop_times.merge(schedule.stops, on="stop_id", how="left")
    st = st[["trip_id", "stop_sequence", "arr_s", "dep_s", "stop_lat", "stop_lon"]]
    st[["stop_lat", "stop_lon"]] = st[["stop_lat", "stop_lon"]].astype(float)
    gps = raw_export.build(gps, st)
    gps = sample_gps(
        gps.loc[gps.service_date.eq(DAY) & gps.trip_id.isin(net.trips.index)]
    )
    if gps.empty:
        raise ValueError("brak GPS dla końcowej doby")
    for selected, name in [
        (gps, "gps-city"),
        (gps.loc[gps.route_id.eq("179")], "gps-179"),
    ]:
        path = folder / (name + ".jsonl")
        selected.to_json(path, orient="records", lines=True, force_ascii=False)
        meta = {
            "schema_version": 1,
            "source": "obs",
            "run_id": f"final-v1-{DAY}-{name}",
            "service_date": DAY,
            "gtfs": network["meta"]["gtfs"],
            "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
            "t_min": int(selected.t.min()),
            "t_max": int(selected.t.max()),
            "rows": len(selected),
            "vehicles": int(selected.vehicle_id.nunique()),
            "routes": sorted(selected.route_id.unique()),
            "sha256": sha256(path),
            **sources,
        }
        path.with_suffix(".meta.json").write_text(json.dumps(meta, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument("--publish", action="store_true")
    args = parser.parse_args()
    setup_logging()
    root = args.root.resolve()
    output = root / "unity-demo-v1"
    if output.exists():
        raise FileExistsError(output)
    for source in [
        root / "raw-inputs",
        root / "selected-model",
        root / "selected-model/models",
    ]:
        verify_snapshot(source)
    detailed = root / "comparison-detailed-test-v1"
    if not completed_partition(detailed, DAY):
        raise ValueError("brak zweryfikowanego przebiegu referencyjnego")
    schedule = load_schedule(root / "raw-inputs/static")
    net = build_network(index_schedule(schedule), DAY, "Europe/Warsaw")
    cfg, _ = ModelRegistry.load(root / "selected-model/models").resolve(
        sorted(net.trips.route_id.unique())
    )
    model = cfg.model
    selected = select_trips(net, None)
    noise = draw_noise(net, model, CalibrationContext.day_seed(SEED, DAY))
    starts = chronological_boundary(net, selected, noise, model, None)
    delay = run_chronological(net, selected, noise, model, starts)
    events = to_events(net, selected, delay, "final-export", SEED)
    expected_path = detailed / "partitions" / DAY / "example-m3-events.parquet"
    expected = pd.read_parquet(expected_path).set_index(["trip_id", "stop_sequence"])
    actual = events.set_index(["trip_id", "stop_sequence"]).reindex(expected.index)
    np.testing.assert_allclose(
        actual[["arr_ts", "dep_ts"]], expected[["arr_ts", "dep_ts"]], atol=1e-6, rtol=0
    )
    if len(events) != len(expected):
        raise ValueError("inny zakres pełnej sieci")
    network = geometry(schedule, net, root / "raw-inputs/static")
    output.mkdir()
    (output / "network.json").write_text(json.dumps(network, ensure_ascii=False) + "\n")
    sources = {
        "selected_model_sha256": sha256(root / "selected-model/snapshot.json"),
        "reference_events_sha256": sha256(expected_path),
        "raw_snapshot_sha256": sha256(root / "raw-inputs/snapshot.json"),
        "network_sha256": sha256(output / "network.json"),
        "producer_sha256": sha256(Path(__file__)),
    }
    for name, subset in [
        ("des-city", events),
        ("des-179", events.loc[events.route_id.eq("179")]),
    ]:
        export_events(
            subset,
            network,
            model,
            output,
            name,
            sources,
            family="line-179" if name == "des-179" else "city-incident",
        )
        logger.info("Wyeksportowano %s", name)
    protocol = json.loads((root / "scenario-disruptions/run.json").read_text())[
        "identity"
    ]
    loc = next(p for p in protocol["locations"] if p["id"] == "P1")
    shock = SegmentShock(loc["from_stop"], loc["to_stop"], 59400, 61200, 300)
    incident = run_chronological(
        net, selected, apply_shocks(noise, net, model, (shock,)), model, starts
    )
    changed = to_events(net, selected, incident, "final-incident", SEED)
    export_events(
        changed, network, model, output, "incident", sources, family="city-incident"
    )
    export_gps(root, net, schedule, network, output, sources)
    shutil.copyfile(Path(__file__), output / "producer.py")
    manifest = {
        "service_date": DAY,
        "seed": SEED,
        "day_seed": CalibrationContext.day_seed(SEED, DAY),
        "purpose": "Ilustracja pierwszego seeda pierwszej zwykłej roboczej doby TEST; nie średnia prognoza.",
        "sources": sources,
        "n_trips": len(net.trips),
        "n_routes": int(net.trips.route_id.nunique()),
        "files": {p.name: sha256(p) for p in sorted(output.iterdir()) if p.is_file()},
    }
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    if args.publish:
        destination = ROOT / "unity/Assets/StreamingAssets/data/final_v1"
        shutil.copytree(output, destination)
    logger.info("Gotowy pakiet: %s", output)


if __name__ == "__main__":
    main()
