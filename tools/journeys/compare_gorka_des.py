"""Porównuje cztery oferty dla Górki Narodowej po dodaniu opóźnień DES."""

import argparse
import json
import logging
from bisect import bisect_left
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from math import hypot
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.journeys.router import JourneyRouter
from krakbus.observed.events import index_schedule
from krakbus.scenarios.new_line_audit import audit_trajectory, resource_record
from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.scenarios.new_line_schedule import _merge_added, assign_added_blocks
from krakbus.sim.chronological import run_chronological
from krakbus.sim.network import build_network
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.viz.geo import to_xz
from tools.journeys.compare_gorka_offers import (
    BAREI_BACK,
    BAREI_OUT,
    DAYS,
    LIMITS,
    MINUTES,
    POINTS,
    RELATIONS,
    TURNAROUND_S,
    TZ,
    _day_offers,
    _day_start,
    _prepare,
    _shift_128,
)
from tools.journeys.compare_libertow_offers import _shift

logger = logging.getLogger(__name__)
BUS_ARCHIVE = "GTFS_KRK_A_20261113_122531.zip"
STARTS = MINUTES[::3]
DONORS = ("128", "139")
ADDED = ("przez_park", "do_czyzyn")
EVENING_STARTS = tuple(minute for minute in MINUTES if minute >= 19 * 60)
MAIN_RELATIONS = tuple(pair for pair in RELATIONS if "Górka Narodowa P+R" in pair)
DEPARTURE_OFFSETS = (-5, 0, 5)


def _shift_offer(trips, offset_min):
    # Te same identyfikatory zachowują sparowane losowania po zmianie godzin.
    return tuple(
        replace(trip, stops=tuple(_shift(v, offset_min * 60) for v in trip.stops))
        for trip in trips
    )


def _retime_network(original, offsets):
    trips = original.trips.copy()
    stops = original.stop_times.copy()
    edits = {tid.removeprefix("A:"): shift for tid, shift in offsets.items()}
    if not set(edits) <= set(trips.index[trips.route_id.eq("128")]):
        raise ValueError("Przesunięto kurs spoza linii 128")
    touched_blocks = trips.loc[list(edits), "block_key"]
    blocks = trips.block_key.isin(touched_blocks)
    if not trips.loc[blocks, "route_id"].eq("128").all():
        raise ValueError("Przesunięcie obejmuje obieg współdzielony z inną linią")
    shift = trips.index.to_series().map(edits).fillna(0)
    trips["start_s"] += shift
    trips["end_s"] += shift
    visit_shift = stops.trip_id.map(edits).fillna(0)
    stops["arr_s"] += visit_shift
    stops["dep_s"] += visit_shift
    gaps = trips.start_s - trips.prev_trip.map(trips.end_s)
    minimum = original.trips.layover_in_s.clip(upper=TURNAROUND_S)
    endpoints = ~trips.loc[blocks, "block_key"].duplicated() | ~trips.loc[
        blocks, "block_key"
    ].duplicated(keep="last")
    if (gaps[blocks] < minimum[blocks] - 1e-6).any() or shift.loc[
        endpoints.index[endpoints]
    ].ne(0).any():
        raise ValueError("Przesunięcie narusza przerwy lub godziny pracy pojazdu")
    trips["layover_in_s"] = gaps
    return replace(original, trips=trips, stop_times=stops)


def _stop_ids(stops):
    mpk_by_code = defaultdict(list)
    result = {}
    for sid, stop in stops.items():
        if sid.startswith("A:"):
            result[sid] = sid.removeprefix("A:")
            if stop.code:
                mpk_by_code[stop.code].append(stop)
    for sid, stop in stops.items():
        if sid.startswith("M:"):
            point = to_xz(stop.lat, stop.lon)
            candidates = sorted(
                (hypot(point[0] - x, point[1] - z), other.stop_id)
                for other in mpk_by_code[stop.code]
                for x, z in (to_xz(other.lat, other.lon),)
            )
            result[sid] = (
                result[candidates[0][1]]
                if candidates and candidates[0][0] <= 4
                else sid
            )
    return result


def _add(original, extra, stop_ids):
    trips, rows = [], []
    for trip in extra:
        visits = tuple(_shift(v, -original.day_start) for v in trip.stops)
        trips.append(
            {
                "trip_id": trip.trip_id,
                "route_id": trip.route_id,
                "direction_id": trip.trip_id.split(":")[-2],
                "start_s": visits[0].departure_s,
                "end_s": visits[-1].arrival_s,
                "block_key": trip.trip_id,
                "blk_idx": 0,
                "prev_trip": None,
                "layover_in_s": np.nan,
            }
        )
        for i, visit in enumerate(visits):
            following = visits[i + 1] if i + 1 < len(visits) else None
            rows.append(
                {
                    "trip_id": trip.trip_id,
                    "stop_sequence": i,
                    "stop_id": stop_ids[visit.stop_id],
                    "arr_s": visit.arrival_s,
                    "dep_s": visit.departure_s,
                    "t_s": following.arrival_s - visit.departure_s if following else 0,
                    "to_stop": stop_ids[following.stop_id] if following else None,
                }
            )
    return _merge_added(original, trips, rows)


def _positions(table, net, stop_ids):
    positions = {}
    for trip in table.trips:
        if not trip.route_id.startswith(("A:", "variant:")):
            continue
        tid = trip.trip_id.removeprefix("A:")
        row = net.trips.loc[tid]
        indexes = np.arange(row.row_start, row.row_start + row.n_rows)
        times = net.stop_times.iloc[indexes]
        if tuple(times.stop_id) != tuple(stop_ids[v.stop_id] for v in trip.stops) or (
            not np.array_equal(
                times[["arr_s", "dep_s"]].to_numpy() + net.day_start,
                [(v.arrival_s, v.departure_s) for v in trip.stops],
            )
        ):
            raise ValueError(f"Różny rozkład wyszukiwarki i DES dla {tid}")
        positions[trip.trip_id] = indexes
    return positions


def _actual_trips(trips, positions, delays):
    return tuple(
        replace(
            trip,
            stops=tuple(
                _shift(v, delays[i])
                for v, i in zip(trip.stops, positions[trip.trip_id], strict=True)
            ),
        )
        if trip.trip_id in positions
        else trip
        for trip in trips
    )


def _barei_visits(trips):
    arrivals, departures = defaultdict(dict), defaultdict(dict)
    for trip in trips:
        for seq, visit in enumerate(trip.stops):
            key = (trip.trip_id, seq, visit.stop_id, trip.route_id)
            if trip.route_id == "A:128":
                if visit.stop_id == BAREI_OUT and visit.dropoff and seq:
                    arrivals["do_czyzyn"][key] = visit.arrival_s
                if (
                    visit.stop_id == BAREI_BACK
                    and visit.pickup
                    and seq < len(trip.stops) - 1
                ):
                    departures["do_gorki"][key] = visit.departure_s
            if trip.route_id in {"A:138", "A:139", "M:152"}:
                if (
                    visit.stop_id in {"A:9375", "M:3532"}
                    and visit.pickup
                    and seq < len(trip.stops) - 1
                ):
                    departures["do_czyzyn"][key] = visit.departure_s
                if (
                    visit.stop_id in {BAREI_OUT, "A:7445", "M:3533"}
                    and visit.dropoff
                    and seq
                ):
                    arrivals["do_gorki"][key] = visit.arrival_s
    return arrivals, departures


def _choices(departures, walking, sources):
    choices = {}
    targets = {key[2] for key in departures}
    for source in sorted({key[2] for key in sources}):
        distances = walking.distances(source, LIMITS.transfer_limit_m)
        slacks = {
            target: distances[target] / LIMITS.walking_speed_m_s
            + LIMITS.transfer_buffer_s
            for target in sorted(targets & distances.keys())
        }
        if not slacks:
            continue
        choices[source] = [
            (clock - slacks[key[2]], clock, key)
            for key, clock in departures.items()
            if key[2] in slacks
        ]
        choices[source].sort()
    return choices


def _first_departure(options, arrival):
    return min(
        options[bisect_left(options, (arrival,)) :],
        key=lambda opt: opt[1:],
        default=None,
    )


def _connections(trips, walking, day):
    arrivals, departures = _barei_visits(trips)
    midnight = _day_start(day)
    pairs = []
    for direction, incoming in arrivals.items():
        choices = _choices(departures[direction], walking, incoming)
        for key, arrival in incoming.items():
            if midnight + 19 * 3600 <= arrival < midnight + 22 * 3600:
                first = _first_departure(choices.get(key[2], ()), arrival)
                if first is None:
                    raise ValueError(
                        f"Brak planowej przesiadki przy Rondzie Barei: {key}"
                    )
                ready, departure, onward = first
                pairs.append(
                    (direction, key, onward, departure - ready, departure - arrival)
                )
    return pairs


def _transfer_results(pairs, trips, walking):
    arrivals, departures = _barei_visits(trips)
    choices = {
        direction: _choices(outgoing, walking, arrivals[direction])
        for direction, outgoing in departures.items()
    }
    for direction, incoming, onward, minimum, planned_gap in pairs:
        arrival = arrivals[direction][incoming]
        departure = departures[direction][onward]
        following = _first_departure(choices[direction][incoming[2]], arrival)
        next_gap = following[1] - arrival if following is not None else None
        margin = departure - arrival - minimum
        yield {
            "direction": direction,
            "incoming": incoming[0],
            "incoming_visit": incoming[1],
            "onward": onward[0],
            "incoming_route": incoming[3],
            "onward_route": onward[3],
            "planned_gap_s": planned_gap,
            "transfer_minimum_s": minimum,
            "realized_margin_s": margin,
            "caught": margin >= 0,
            "next_gap_s": next_gap,
        }


def _network_visits(net):
    return pd.MultiIndex.from_frame(net.stop_times[["trip_id", "stop_sequence"]])


def _run_day(task):
    (
        day,
        archive,
        table,
        walking,
        nearby,
        seams,
        shifts,
        planned,
        frozen,
        output,
        seeds,
        departure_sensitivity,
    ) = task
    pending = [
        seed for seed in seeds if not completed_partition(output, f"{day}-s{seed}")
    ]
    if not pending:
        return
    with TemporaryDirectory(prefix="krakbus-gorka-gtfs-") as folder:
        (Path(folder) / archive.name).symlink_to(archive.resolve())
        original = build_network(
            index_schedule(load_schedule(Path(folder))), day.isoformat(), TZ.key
        )
    if original.day_start != _day_start(day):
        raise ValueError("Inny początek doby w rozkładzie i DES")

    stop_ids = _stop_ids(table.stops)
    nominal, resources = _day_offers(day, table, nearby, seams, shifts)
    offers = {(name, 0): trips for name, trips in nominal.items()}
    positions, tables, networks = (
        {},
        {},
        {
            ("bazowy", 0): original,
            ("zgrana_128", 0): _retime_network(original, shifts),
        },
    )
    base_trips = nominal["bazowy"]
    extra = {name: nominal[name][len(base_trips) :] for name in ADDED}
    bank_network = _add(original, extra[ADDED[0]] + extra[ADDED[1]], stop_ids)
    for cost in resources:
        name = cost["variant"]
        ids = tuple(trip.trip_id for trip in extra[name])
        for offset in DEPARTURE_OFFSETS if departure_sensitivity else (0,):
            added = _shift_offer(extra[name], offset) if offset else extra[name]
            key = (name, offset)
            offers[key] = base_trips + added
            net = assign_added_blocks(
                _add(original, added, stop_ids), ids, TURNAROUND_S
            )
            resource = resource_record(net, ids)
            if resource["blocks"] != cost["buses"] or not np.isclose(
                resource["occupied_hours"], cost["hours"]
            ):
                raise ValueError(f"Inna liczba pojazdów lub pojazdogodzin w {key}")
            networks[key] = net

    visits = _network_visits(original)
    stable = (
        original.stop_times.trip_id.map(original.trips.route_id).ne("128").to_numpy()
    )
    align = {}
    for name, trips in offers.items():
        net = networks[name]
        tables[name] = replace(table, trips=trips)
        positions[name] = _positions(tables[name], net, stop_ids)
        align[name] = _network_visits(net).get_indexer(visits)
        if (align[name] < 0).any():
            raise ValueError(f"Brak pozycji oryginalnego kursu w {name}")
    connection_trips = {
        "bazowy": table.trips,
        "zgrana_128": _shift_128(table.trips, shifts),
    }
    connection_ids = {
        trip.trip_id
        for trip in table.trips
        if trip.route_id in {"A:128", "A:138", "A:139", "M:152"}
    }
    connections, connection_positions = {}, {}
    for name, trips in connection_trips.items():
        retained = tuple(t for t in trips if t.trip_id in connection_ids)
        connection_trips[name] = retained
        connections[name] = _connections(retained, walking, day)
        connection_positions[name] = _positions(
            replace(table, trips=retained), networks[name, 0], stop_ids
        )

    registry = ModelRegistry.load(frozen / "models")
    cfg, origins = registry.resolve(sorted(original.trips.route_id.unique()))
    if any(origins.get(route) != "route" for route in DONORS):
        raise ValueError("Brak indywidualnego dopasowania 128 lub 139")
    model = cfg.model
    horizon = max(
        net.stop_times[["arr_s", "dep_s"]].max().max() for net in networks.values()
    )
    labels = {
        key: rows.set_index(["origin", "destination", "start_min"]).total_min.to_dict()
        for key, rows in planned.groupby("variant")
    }
    query_relations = MAIN_RELATIONS if departure_sensitivity else RELATIONS
    query_minutes = EVENING_STARTS if departure_sensitivity else STARTS
    for seed in pending:
        actual_seed = CalibrationContext.day_seed(seed, original.service_date)
        noise = draw_noise(original, model, actual_seed)
        bank = extend_base_noise(
            original, noise, bank_network, model, actual_seed, horizon
        )
        base = run_chronological(
            original, np.arange(len(original.trips)), noise, model, {}
        )
        rows, audits, transfers = [], [], []
        for (name, offset), net in networks.items():
            key = (name, offset)
            for donor in DONORS if name in ADDED else ("-",):
                delays, local = base, model
                if name in ADDED:
                    local = replace(
                        model,
                        routes=model.routes | {f"variant:{name}": model.routes[donor]},
                    )
                if name != "bazowy":
                    local_noise = remap_new_line_noise(
                        original,
                        bank,
                        net,
                        local,
                        actual_seed,
                        bank_network=bank_network,
                    )
                    delays = run_chronological(
                        net, np.arange(len(net.trips)), local_noise, local, {}
                    )
                error = np.abs(delays[align[key]] - base)
                if (error[stable] if name == "zgrana_128" else error).max() > 1e-6:
                    raise ValueError(f"Wariant {name} ingeruje w niezmieniane kursy")
                label = {
                    "date": day.isoformat(),
                    "seed": seed,
                    "variant": name,
                    "donor": donor,
                }
                if departure_sensitivity:
                    label["offset_min"] = offset
                audits.append(
                    {
                        **label,
                        **audit_trajectory(net, delays, local),
                        "max_original_shift_s": error.max(),
                    }
                )
                actual = replace(
                    tables[key],
                    trips=_actual_trips(offers[key], positions[key], delays),
                )
                router = JourneyRouter(actual, walking)
                for a, b in query_relations:
                    for minute in query_minutes:
                        found = router.find(
                            POINTS[a],
                            POINTS[b],
                            original.day_start + minute * 60,
                            LIMITS,
                        )
                        expected = (
                            labels[name][a, b, minute] * 60 if not offset else None
                        )
                        rows.append(
                            {
                                **label,
                                "origin": a,
                                "destination": b,
                                "start_min": minute,
                                "planned_total_s": expected,
                                "realized_total_s": found.total_s,
                                "realized_transfers": found.transfers
                                if found.total_s is not None
                                else None,
                                "uses_added": any(
                                    leg.route_id.startswith("variant:")
                                    for leg in found.legs
                                ),
                            }
                        )
                if name in connections:
                    actual_connections = _actual_trips(
                        connection_trips[name], connection_positions[name], delays
                    )
                    transfers.extend(
                        {**label, **row}
                        for row in _transfer_results(
                            connections[name], actual_connections, walking
                        )
                    )
        write_partition(
            output,
            f"{day}-s{seed}",
            {
                "journeys.parquet": pd.DataFrame(rows),
                "barei.parquet": pd.DataFrame(transfers),
                "audit.parquet": pd.DataFrame(audits),
            },
        )
        logger.info("Górka Narodowa %s, ziarno %d ukończone", day, seed)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/final-v1-extended-test"
    )
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--inputs", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replications", type=int, default=10)
    parser.add_argument("--workers", type=int, default=3)
    parser.add_argument(
        "--departure-sensitivity",
        action="store_true",
        help="Cztery relacje P+R wieczorem co 5 min i cała dodatkowa oferta przesunięta o ±5 min.",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    decision = yaml.safe_load(args.decision.read_text())
    if not 1 <= args.replications <= len(decision["seeds"]) or args.workers < 1:
        parser.error("Niepoprawna liczba powtórzeń lub wykonawców")
    frozen = args.root / "selected-model"
    if (
        decision["chosen_des_variant"] != "m3"
        or sha256(frozen / "snapshot.json")
        != decision["selected_model_snapshot_sha256"]
        or sha256(frozen / "models/snapshot.json") != decision["registry_sha256"]
    ):
        raise ValueError("Niezgodny model wybrany na SELECT")
    verify_snapshot(frozen)
    verify_snapshot(frozen / "models")
    archive = args.root / "raw-inputs/static" / BUS_ARCHIVE
    raw = json.loads((args.root / "raw-inputs/snapshot.json").read_text())["files"]
    if raw[f"static/{BUS_ARCHIVE}"] != sha256(archive):
        raise ValueError("Inna wersja zamrożonego GTFS autobusów")
    cohort = verify_snapshot(args.root / "cohort-inputs")["metadata"]["cohorts"]
    if not {d.isoformat() for d in DAYS} <= set(cohort["test"]):
        raise ValueError("Doby Górki Narodowej muszą należeć do zwykłego TEST")

    plan_path = args.plan / "manifest.json"
    previous = json.loads(plan_path.read_text())
    (daily, walking, nearby, _, seams, files) = _prepare(archive, args.inputs)
    hashes = {path.name: sha256(path) for path in files}
    expected_hashes = {
        Path(path).name: digest for path, digest in previous["sources"].items()
    }
    if hashes != expected_hashes:
        raise ValueError("Inne wejścia niż w pilotażu planowym")
    shifts_path = args.plan / "retimed-trips.csv"
    planned_path = args.plan / "journeys.csv"
    timetable = pd.read_csv(planned_path)
    starts = EVENING_STARTS if args.departure_sensitivity else STARTS
    timetable = timetable[timetable.start_min.isin(starts)]
    keys = ["date", "variant", "origin", "destination", "start_min"]
    if (
        len(timetable) != len(DAYS) * 4 * len(RELATIONS) * len(starts)
        or timetable[keys].duplicated().any()
    ):
        raise ValueError("Niepełna siatka pilotażu planowego")
    shifts = pd.read_csv(shifts_path)
    seeds = decision["seeds"][: args.replications]
    partition_set = {
        "kind": "gorka-narodowa-des-offsets-v1"
        if args.departure_sensitivity
        else "gorka-narodowa-des-v1",
        "model": decision["selected_model_snapshot_sha256"],
        "seeds": seeds,
        "dates": [day.isoformat() for day in DAYS],
        "start_minutes": list(starts),
        "donors": list(DONORS),
        "inputs": hashes
        | {p.name: sha256(p) for p in (plan_path, shifts_path, planned_path)},
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/journeys/compare_gorka_des.py",
                "tools/journeys/compare_gorka_offers.py",
                "tools/journeys/compare_libertow_offers.py",
            ),
        ),
    }
    if args.departure_sensitivity:
        partition_set["offsets_min"] = list(DEPARTURE_OFFSETS)
        partition_set["relations"] = MAIN_RELATIONS
    tasks = []
    for day, table in daily.items():
        selected = shifts.loc[shifts.date.eq(day.isoformat())]
        if selected.trip_id.duplicated().any():
            raise ValueError(f"Powtórzone kursy do przesunięcia w {day}")
        offsets = dict(zip(selected.trip_id, selected.shift_min * 60, strict=True))
        tasks.append(
            (
                day,
                archive,
                table,
                walking,
                nearby,
                seams,
                offsets,
                timetable[timetable.date.eq(day.isoformat())],
                frozen,
                args.output,
                seeds,
                args.departure_sensitivity,
            )
        )
    with exclusive_run(args.output):
        open_run(args.output, partition_set, resume=True)
        if args.workers == 1:
            for task in tasks:
                _run_day(task)
        else:
            with ProcessPoolExecutor(max_workers=min(args.workers, len(tasks))) as pool:
                for _ in pool.map(_run_day, tasks):
                    pass


if __name__ == "__main__":
    main()
