"""Odtwarza zamrożoną replikację S6 i przygotowuje scenę Unity."""

import argparse
import json
from dataclasses import asdict
from hashlib import sha256 as hash_bytes
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.scenarios.new_line_audit import audit_trajectory
from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.scenarios.new_line_profiles import load_new_line_design
from krakbus.scenarios.new_line_runner import _prepare, _score, _settings
from krakbus.sim.chronological import run_chronological
from krakbus.sim.network import Network
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition
from krakbus.viz.des_replay import build_positions, write_replay
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON, to_xz

DAY = "2026-10-14"
REPLICATION = 0
MODEL = "frequent"
HEADWAYS = (900, 1200)
SCENARIOS = ROOT / "data/processed/scenarios"
DEFAULT_OUTPUT = ROOT / "unity/Assets/StreamingAssets/data/s6_hypothetical"
GEOMETRY = "segments-street-v2.geojson"


def _load_plans(folder, original):
    plans = {}
    # Kolejność jest taka sama jak w S6: rozstrzyga remis wielkości banku szumu.
    for headway in (900, 600, 1200):
        for offer in ("new_line", "strengthening"):
            prefix = folder / f"{DAY}-{offer}-{headway}"
            plans[offer, headway] = Network(
                DAY,
                original.day_start,
                pd.read_parquet(f"{prefix}-trips.parquet").set_index("trip_id"),
                pd.read_parquet(f"{prefix}-stops.parquet"),
                pd.read_parquet(f"{prefix}-segments.parquet").set_index("seg_id"),
            )
    return plans


def _network(geometry, stops, route):
    segments = []
    stop_ids = set()
    vertices = []
    for feature in json.loads(geometry.read_text())["features"]:
        info = feature["properties"]
        start, end = info["from_stop"], info["to_stop"]
        stop_ids.update((start, end))
        lon, lat = np.asarray(feature["geometry"]["coordinates"], float).T
        points = np.column_stack(to_xz(lat, lon))
        vertices.extend(points)
        segments.append(
            {
                "from_stop": start,
                "to_stop": end,
                "routes": [route],
                "points": points.ravel().tolist(),
                "requires_review": info["status"] != "source_geometry_only",
            }
        )
    stops = stops.drop_duplicates("stop_id").set_index("stop_id").loc[sorted(stop_ids)]
    x, z = to_xz(stops.stop_lat, stops.stop_lon)
    vertices.extend(zip(x, z, strict=True))
    x_min, z_min = np.min(vertices, axis=0)
    x_max, z_max = np.max(vertices, axis=0)
    return {
        "meta": {
            "schema_version": 1,
            "gtfs": "S6-v1",
            "origin": {"lat": ORIGIN_LAT, "lon": ORIGIN_LON},
            "bbox": {"x_min": x_min, "x_max": x_max, "z_min": z_min, "z_max": z_max},
        },
        "stops": [
            {"stop_id": s.Index, "name": s.stop_name, "x": float(s.x), "z": float(s.z)}
            for s in stops.assign(x=x, z=z).itertuples()
        ],
        "segments": segments,
    }


def _verify(net, delay, model, settings, labels, partition, route, original_error):
    audit = pd.read_parquet(partition / "audit.parquet")
    routes = pd.read_parquet(partition / "routes.parquet")
    filters = {key: value for key, value in labels.items() if key not in ("day", "rep")}
    expected = audit.loc[audit[list(filters)].eq(pd.Series(filters)).all(axis=1)]
    actual = audit_trajectory(net, delay, model) | {"original_error_s": original_error}
    np.testing.assert_allclose(
        list(actual.values()), expected[list(actual)].iloc[0], atol=1e-9, rtol=0
    )
    _, actual_routes = _score(net, delay, labels, settings)
    expected_routes = routes.loc[
        routes[list(filters)].eq(pd.Series(filters)).all(axis=1)
        & routes.route_id.eq(route)
    ]
    actual_route = actual_routes.loc[actual_routes.route_id.eq(route)]
    pd.testing.assert_frame_equal(
        actual_route.reset_index(drop=True),
        expected_routes[actual_route.columns].reset_index(drop=True),
        atol=1e-9,
        rtol=0,
    )


def export_demo(frozen: Path, street: Path, output: Path) -> None:
    """Eksportuje trajektorie, rozkłady przystankowe i obiegi dwóch ofert S6.

    Args:
        frozen: Katalog ukończonego pełnego S6-v1 z partycjami.
        street: Katalog audytu ulicznego z geometrią v2 i manifestem SHA-256.
        output: Katalog danych StreamingAssets dla sceny.

    Raises:
        ValueError: Wejścia lub odtworzone wyniki odbiegają od zamrożonego S6.
    """
    run_path = frozen / "run.json"
    run_sha = sha256(run_path)
    identity = json.loads(run_path.read_text())["identity"]
    checks = json.loads((frozen / "checks.json").read_text())
    key = f"{DAY}-{REPLICATION:04d}"
    if (
        identity["revision"] != "S6-v1"
        or identity["mode"] != "full"
        or not checks["complete"]
        or checks["run_sha256"] != run_sha
        or not all(completed_partition(frozen, k) for k in ("inputs", "plans", key))
    ):
        raise ValueError("wymagany ukończony, niezmieniony pełny przebieg S6-v1")
    for filename, digest in identity["code"].items():
        path = ROOT / filename
        if not path.is_file() or sha256(path) != digest:
            raise ValueError(f"niezgodny kod zamrożonego S6: {filename}")
    for library, expected_version in identity["libraries"].items():
        if version(library) != expected_version:
            raise ValueError(f"niezgodna wersja biblioteki zamrożonego S6: {library}")
    root = frozen / "partitions"
    settings = _settings(root / "inputs/config.yaml")
    raw = load_new_line_design(root / "inputs/design.yaml")
    raw["settings"] = settings
    inputs, base, _, bundles, _, _ = _prepare(raw, settings)
    models = json.loads(json.dumps({k: asdict(v) for k, v in bundles.items()}))
    if settings != identity["settings"] or models != identity["models"]:
        raise ValueError("niezgodne ustawienia lub modele")
    original = inputs.networks[DAY]
    plans = _load_plans(root / "plans", original)
    bank_net = max([original, *plans.values()], key=lambda net: len(net.segments))
    horizon = max(
        net.stop_times[["arr_s", "dep_s"]].max().max()
        for net in [original, *plans.values()]
    )
    seed = CalibrationContext.day_seed(settings["base_seed"] + REPLICATION, DAY)
    noise = draw_noise(original, base, seed)
    bank = extend_base_noise(original, noise, bank_net, base, seed, horizon)
    reference = run_chronological(
        original, np.arange(len(original.trips)), noise, base, {}
    )
    original_keys = pd.MultiIndex.from_frame(
        original.stop_times[["trip_id", "stop_sequence"]]
    )
    geometry = street / GEOMETRY
    geometry_sha = sha256(geometry)
    if (
        geometry_sha
        != json.loads((street / "manifest-sha256.json").read_text())[GEOMETRY]
    ):
        raise ValueError("zmieniona geometria audytu ulicznego")
    route = raw["route_id"]
    stops = pd.read_parquet(root / "inputs/evaluation/stops.parquet")
    network = _network(geometry, stops, route)
    network_bytes = json.dumps(network, ensure_ascii=False, indent=2).encode()
    model = bundles[MODEL]
    exports = []
    plan_files = {}
    for headway in HEADWAYS:
        net = plans["new_line", headway]
        noise = remap_new_line_noise(
            original, bank, net, model, seed, bank_network=bank_net
        )
        selected = np.arange(len(net.trips))
        delay = run_chronological(net, selected, noise, model, {})
        keys = pd.MultiIndex.from_frame(net.stop_times[["trip_id", "stop_sequence"]])
        old_rows = keys.get_indexer(original_keys)
        if (old_rows < 0).any():
            raise ValueError("brak oryginalnych zdarzeń")
        original_error = float(np.max(np.abs(delay[old_rows] - reference)))
        labels = {
            "day": DAY,
            "rep": REPLICATION,
            "offer": "new_line",
            "headway_s": headway,
            "model": MODEL,
        }
        _verify(net, delay, model, settings, labels, root / key, route, original_error)
        run_id = f"S6_{DAY}_r{REPLICATION:02}_{MODEL}_{headway}s"
        events = to_events(net, selected, delay, run_id, seed)
        events = events.loc[events.route_id.eq(route)]
        trips = net.trips.loc[net.trips.route_id.eq(route)]
        stop_times = net.stop_times.loc[net.stop_times.trip_id.isin(trips.index)]
        keys = ["trip_id", "stop_sequence", "stop_id"]
        pd.testing.assert_frame_equal(
            stop_times[keys].reset_index(drop=True),
            events[keys].reset_index(drop=True),
        )
        if not events.vehicle_id.eq(events.trip_id.map(trips.block_key)).all():
            raise ValueError("pojazdy replayu nie odpowiadają planowym obiegom")
        run = {
            "run_id": run_id,
            "model_variant": "chronological-v1",
            "model": {"min_travel_s": model.min_travel_s},
            "scenario_pair_id": f"s6:{run_sha}:{geometry_sha}:{DAY}:{REPLICATION}:{MODEL}",
            "scenario_name": f"S6 - co {headway // 60} min",
            "seed": seed,
            "service_date": DAY,
        }
        rows, meta = build_positions(events, network, run)
        if (
            events.direction_id.nunique() != 2
            or meta["accepted_trips"] != meta["input_trips"]
            or meta["diagnostics"]["missing_segments"]
            or meta["diagnostics"]["missing_stops"]
        ):
            raise ValueError(f"niekompletny replay: {meta}")
        meta.update(
            s6_run_sha256=run_sha,
            s6_replication=REPLICATION,
            s6_model=MODEL,
            geometry_sha256=geometry_sha,
            headway_s=headway,
            hypothetical=True,
        )
        name = f"s6_{headway}"
        # Zachowujemy czasy planowe w sekundach doby GTFS. block_key łączy kursy
        # w obieg i odpowiada vehicle_id w JSONL; blk_idx ustala ich kolejność.
        files = {
            f"{name}_plan_trips.csv": trips.reset_index()[
                [
                    "trip_id",
                    "route_id",
                    "direction_id",
                    "block_key",
                    "blk_idx",
                    "prev_trip",
                    "start_s",
                    "end_s",
                    "layover_in_s",
                ]
            ],
            f"{name}_plan_stops.csv": stop_times[keys + ["arr_s", "dep_s"]],
        }
        contents = {
            filename: table.to_csv(index=False).encode()
            for filename, table in files.items()
        }
        meta["plan_files"] = {
            filename: hash_bytes(content).hexdigest()
            for filename, content in contents.items()
        }
        plan_files.update(contents)
        exports.append((rows, meta, name))
    output.mkdir(parents=True, exist_ok=True)
    atomic_write_bytes(output / "network.json", network_bytes)
    for filename, content in plan_files.items():
        atomic_write_bytes(output / filename, content)
    for rows, meta, name in exports:
        write_replay(rows, meta, output, name)


def main() -> None:
    """Uruchamia eksport lokalnych danych pokazu Unity."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frozen", type=Path, default=SCENARIOS / "s6-full-v1")
    parser.add_argument(
        "--street", type=Path, default=SCENARIOS / "s6-street-final-20261105-v1"
    )
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    export_demo(args.frozen, args.street, args.output)


if __name__ == "__main__":
    main()
