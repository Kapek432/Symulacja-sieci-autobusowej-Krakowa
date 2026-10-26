"""Trajektorie DES po lamanych sieci; model i geometria pozostaja w Pythonie."""

import hashlib
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.observed.manifest import atomic_write_bytes
from krakbus.viz.geo import ORIGIN_LAT, ORIGIN_LON

log = logging.getLogger(__name__)


def build_positions(
    events, network, run, step_s=5, timezone="Europe/Warsaw", geometry_tolerance_m=100
):
    """Buduje trajektorie DES po geometrii trasy i metadane replayu.

    Prędkość jest stała względem długości łuku odcinka. Wierzchołki łamanej są
    dodatkowymi próbkami, aby interpolacja w Unity nie ścinała zakrętów. Brak geometrii
    ukrywa przedział, zamiast tworzyć fikcyjny przejazd.

    Args:
        events: Zdarzenia przyjazdów/odjazdów z run_id, czasem Unix i opóźnieniami w
            sekundach.
        network: Graf meta/stops/segments ze wspólnym origin i geometrią w metrach.
        run: Metadane przebiegu, wariantu modelu i użytych wersji GTFS.
        step_s: Docelowy krok próbek w sekundach, z przedziału (0, 120].
        timezone: Strefa interpretacji dnia i lokalnych podpisów czasu.
        geometry_tolerance_m: Dopuszczalna odległość geometrii od słupka w metrach.

    Returns:
        Para (rows, meta): rekordy JSONL i metadane wraz z diagnostyką odrzuceń.

    Raises:
        ValueError: Czas, origin, wersja GTFS lub podstawowy kontrakt wejść są
            niezgodne.
    """
    if not np.isfinite(step_s) or not 0 < step_s <= 120:
        raise ValueError("step_s musi byc w (0, 120]")
    origin = network["meta"]["origin"]
    if (
        not np.isfinite([origin["lat"], origin["lon"]]).all()
        or abs(origin["lat"] - ORIGIN_LAT) > 1e-7
        or abs(origin["lon"] - ORIGIN_LON) > 1e-7
    ):
        raise ValueError("origin sieci niezgodny z replayem")
    gtfs = network["meta"].get("gtfs")
    versions = run.get("gtfs_versions", [])
    stamp = Path(gtfs or "").stem.removeprefix("GTFS_KRK_A_")
    if not gtfs or (versions and gtfs not in versions and stamp not in versions):
        raise ValueError("GTFS sieci nie wystepuje w wersjach przebiegu")
    if events.empty:
        raise ValueError("brak zdarzen do replayu")
    events = events.copy()
    for key in ["vehicle_id", "trip_id", "route_id", "stop_id"]:
        events[key] = events[key].astype(str)
    times = events[["arr_ts", "dep_ts"]].to_numpy(float)
    if not np.isfinite(times).all() or (times[:, 1] < times[:, 0]).any():
        raise ValueError("niepoprawne czasy przyjazdu/odjazdu")
    stops = {
        str(s["stop_id"]): np.array([s["x"], s["z"]], float) for s in network["stops"]
    }
    segments = {
        (str(s["from_stop"]), str(s["to_stop"])): s for s in network["segments"]
    }
    diagnostics = {
        "missing_segments": 0,
        "disconnected_transfers": 0,
        "missing_stops": 0,
        "endpoint_connectors": 0,
        "invalid_trips": 0,
        "invalid_trip_ids": [],
    }
    midnight = pd.Timestamp(run["service_date"], tz=timezone).timestamp()
    rows = []

    def span(a, b, points, event, visible=True, layover=False, dwell=False):
        points = np.asarray(points, float)
        lengths = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        keep = np.r_[True, np.diff(lengths) > 1e-8]
        lengths, points = lengths[keep], points[keep]
        duration = b - a
        vertex_times = (
            a + lengths / lengths[-1] * duration
            if lengths[-1] > 0
            else np.array([a, b])
        )
        ts = np.unique(np.r_[np.arange(a, b, step_s), vertex_times, b])
        for t in ts:
            distance = lengths[-1] * ((t - a) / duration if duration > 0 else 0)
            i = max(
                0,
                min(
                    len(points) - 2,
                    np.searchsorted(lengths, distance, side="right") - 1,
                ),
            )
            if len(points) > 1:
                delta = points[i + 1] - points[i]
                fraction = (distance - lengths[i]) / (lengths[i + 1] - lengths[i])
                pos = points[i] + delta * fraction
                bearing = float(np.degrees(np.arctan2(delta[0], delta[1])) % 360)
            else:
                pos, bearing = points[0], 0.0
            rows.append(
                {
                    "t": float(t),
                    "sim_time_s": float(t - midnight),
                    "service_date": run["service_date"],
                    "vehicle_id": event.vehicle_id,
                    "trip_id": event.trip_id,
                    "route_id": event.route_id,
                    "x": float(pos[0]),
                    "z": float(pos[1]),
                    "bearing": bearing,
                    "status": 1 if layover or len(points) == 1 else 2,
                    "delay_s": None
                    if layover
                    else float(
                        event.arr_delay_s if dwell and t < b else event.dep_delay_s
                    ),
                    "layover": layover,
                    "visible": bool(visible),
                    "source": "sim",
                    "run_id": run["run_id"],
                    "seed": run["seed"],
                }
            )

    for _, vehicle in events.groupby("vehicle_id", sort=True):
        trips = sorted(
            (
                g.sort_values("stop_sequence", kind="stable")
                for _, g in vehicle.groupby("trip_id")
            ),
            key=lambda g: g.arr_ts.iloc[0],
        )
        previous = None
        last_accepted_end = float("-inf")
        for trip in trips:
            if trip.stop_sequence.duplicated().any():
                raise ValueError("powtorzony stop_sequence w kursie")
            items = list(trip.itertuples(index=False))
            first = items[0]
            if (trip.arr_ts.to_numpy()[1:] < trip.dep_ts.to_numpy()[:-1]).any() or (
                first.arr_ts < last_accepted_end
            ):
                diagnostics["invalid_trips"] += 1
                diagnostics["invalid_trip_ids"].append(first.trip_id)
                if previous is not None:
                    span(
                        previous.dep_ts,
                        previous.dep_ts,
                        [stops.get(previous.stop_id, np.zeros(2))],
                        previous,
                        False,
                    )
                previous = None
                continue
            if previous is not None:
                same = first.stop_id == previous.stop_id and first.stop_id in stops
                if not same:
                    diagnostics["disconnected_transfers"] += 1
                span(
                    previous.dep_ts,
                    first.arr_ts,
                    [stops.get(previous.stop_id, np.zeros(2))],
                    previous,
                    same,
                    same,
                )
            for index, event in enumerate(items):
                if index:
                    prev = items[index - 1]
                    segment = segments.get((prev.stop_id, event.stop_id))
                    valid = (
                        segment is not None
                        and event.route_id in segment["routes"]
                        and prev.stop_id in stops
                        and event.stop_id in stops
                    )
                    points = (
                        np.asarray(segment["points"], float).reshape(-1, 2)
                        if valid
                        else None
                    )
                    if valid and (len(points) < 2 or not np.isfinite(points).all()):
                        valid = False
                    if valid:
                        # Graf zawiera rzuty slupkow na shape; jawne laczniki zachowuja rzeczywisty postoj.
                        for endpoint, stop in [
                            (points[0], stops[prev.stop_id]),
                            (points[-1], stops[event.stop_id]),
                        ]:
                            if np.linalg.norm(endpoint - stop) > geometry_tolerance_m:
                                valid = False
                            elif np.linalg.norm(endpoint - stop) > 0.1:
                                diagnostics["endpoint_connectors"] += 1
                    if (
                        valid
                        and event.arr_ts == prev.dep_ts
                        and np.linalg.norm(points[-1] - points[0]) > 0.1
                    ):
                        valid = False
                    if valid:
                        points = np.vstack(
                            [stops[prev.stop_id], points, stops[event.stop_id]]
                        )
                    else:
                        diagnostics["missing_segments"] += 1
                        points = [stops.get(prev.stop_id, np.zeros(2))]
                    span(prev.dep_ts, event.arr_ts, points, prev, valid)
                point = stops.get(event.stop_id)
                if point is None:
                    diagnostics["missing_stops"] += 1
                span(
                    event.arr_ts,
                    event.dep_ts,
                    [point if point is not None else np.zeros(2)],
                    event,
                    point is not None,
                    dwell=True,
                )
            previous = items[-1]
            last_accepted_end = previous.dep_ts
    if not rows:
        raise ValueError("brak kursow o poprawnej kolejnosci czasu")
    result = (
        pd.DataFrame(rows)
        .drop_duplicates(["vehicle_id", "t"], keep="last")
        .sort_values(["vehicle_id", "t"], kind="stable")
        .reset_index(drop=True)
    )
    meta = {
        "schema_version": 1,
        "source": "sim",
        "run_id": run["run_id"],
        "model_variant": run.get("model_variant", "legacy"),
        "min_travel_s": run.get("model", {}).get("min_travel_s"),
        "scenario_pair_id": run.get("scenario_pair_id"),
        "scenario_name": run.get("scenario_name"),
        "scenario": run.get("scenario"),
        "seed": run["seed"],
        "service_date": run["service_date"],
        "gtfs": gtfs,
        "origin": origin,
        "routes": sorted(events.route_id.unique()),
        "t_min": float(result.t.min()),
        "t_max": float(result.t.max()),
        "rows": len(result),
        "vehicles": int(result.vehicle_id.nunique()),
        "input_trips": int(events.trip_id.nunique()),
        "accepted_trips": int(result.trip_id.nunique()),
        "step_s": step_s,
        "diagnostics": diagnostics,
        "interpolation": "constant_speed_along_network_polyline; dwell_at_stop; disconnected_hidden",
    }
    return result, meta


def write_replay(rows, meta, destination, name):
    """Zapisuje pozycje i nagłówek bez nadpisania eksportu zdarzeń.

    Args:
        rows: Rekordy trajektorii z build_positions.
        meta: Metadane i diagnostyka replayu.
        destination: Katalog docelowy.
        name: Rdzeń nazw pliku JSONL i metadanych.
    """
    destination = Path(destination)
    content = rows.to_json(orient="records", lines=True, double_precision=15).encode()
    path = destination / f"{name}.jsonl"
    atomic_write_bytes(path, content)
    atomic_write_bytes(
        destination / f"{name}.meta.json",
        json.dumps(
            meta
            | {"data_file": path.name, "sha256": hashlib.sha256(content).hexdigest()},
            indent=2,
        ).encode(),
    )
    return path


def export_replay(args, cfg):
    """Obsługuje eksport DES wskazanego przez argumenty CLI.

    Args:
        args: Argumenty export-unity zawierające run, network i out.
        cfg: Konfiguracja projektu ze ścieżkami danych.
    """
    run_dir = cfg.data.processed_dir / "sim" / args.sim
    run = json.loads((run_dir / "run.json").read_text())
    events = pd.read_parquet(run_dir / "events.parquet")
    if args.routes:
        events = events[events.route_id.astype(str).isin(args.routes)]
    network = json.loads(args.network.read_text())
    import yaml

    from krakbus.config import DEFAULT_CONFIG

    settings = yaml.safe_load(DEFAULT_CONFIG.read_text()).get("unity_replay", {})
    step = args.step_s if args.step_s is not None else settings.get("step_s", 5)
    rows, meta = build_positions(
        events,
        network,
        run,
        step,
        cfg.data.timezone,
        settings.get("geometry_tolerance_m", 100),
    )
    meta["network_sha256"] = hashlib.sha256(args.network.read_bytes()).hexdigest()
    meta["events_sha256"] = hashlib.sha256(
        (run_dir / "events.parquet").read_bytes()
    ).hexdigest()
    meta["run_sha256"] = hashlib.sha256((run_dir / "run.json").read_bytes()).hexdigest()
    path = write_replay(
        rows,
        meta,
        args.out or cfg.data.processed_dir / "unity_samples",
        args.sim + "_replay" + ("_" + "-".join(args.routes) if args.routes else ""),
    )
    log.info(
        "Replay DES: %d pozycji, %d pojazdow -> %s; diagnostyka: %s",
        len(rows),
        meta["vehicles"],
        path,
        meta["diagnostics"],
    )
