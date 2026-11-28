"""Powtarza porównanie ofert Libertowa na realizacjach zamrożonego DES."""

import argparse
import json
import logging
from dataclasses import replace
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
from krakbus.journeys.models import Limits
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
from tools.journeys.compare_libertow_offers import (
    DATES,
    MIN_TURN_MIN,
    PLATFORMS,
    RELATIONS,
    START_MINUTES,
    TZ,
    _build_patterns,
    _extra_235_offers,
    _load_timetable,
    _make_offers,
    _shift,
    _walking,
)

logger = logging.getLogger(__name__)
ARCHIVES = (
    "GTFS_KRK_A_20261113_122531.zip",
    "GTFS_KRK_A_20261113_122531.zip",
    "GTFS_KRK_A_20261119_183239.zip",
)
MINUTES = START_MINUTES[::3]
TRANSFER_S = 300
PLANNING_TRANSFER_S = 480
COORDINATION_SCOPE = "mpk-coordination"
COORDINATED_OFFER = "dodatkowe_235_zgrane"
NEW_ROUTE = "libertow"
LIMITS = Limits(1.2, 0, 0, 0, 0, 1, 0, TRANSFER_S, 4 * 3600)
MAKI_RELATIONS = tuple(
    pair
    for pair in RELATIONS
    if pair[0].startswith("Libertów") and pair[1] == "Czerwone Maki P+R"
)


def _planned_outcome(journey, clocks, transfer_s):
    if journey.total_s is None:
        return "brak_w_planie"
    first, *following = (leg for leg in journey.legs if leg.kind == "ride")
    first_departure = clocks[first.trip_id, first.from_node, first.start_s, "dep"]
    if first_departure < journey.departure_s:
        return "odjazd_przed_startem"
    for next_ride in following:
        arrived = clocks[first.trip_id, first.to_node, first.end_s, "arr"]
        departure = clocks[
            next_ride.trip_id, next_ride.from_node, next_ride.start_s, "dep"
        ]
        if departure < arrived + transfer_s:
            return "utracona_przesiadka"
        first = next_ride
    return "mozliwa"


def _add_to_network(original, extra, expected_hours):
    trips, rows = [], []
    for trip in extra:
        stops = [_shift(visit, -original.day_start) for visit in trip.stops]
        trips.append(
            {
                "trip_id": trip.trip_id,
                "route_id": "235" if trip.route_id == "A:235" else NEW_ROUTE,
                "direction_id": str(trip.trip_id.split(":")[-2]),
                "start_s": stops[0].departure_s,
                "end_s": stops[-1].arrival_s,
                "block_key": trip.trip_id,
                "blk_idx": 0,
                "prev_trip": None,
                "layover_in_s": np.nan,
            }
        )
        for i, visit in enumerate(stops):
            following = stops[i + 1] if i + 1 < len(stops) else None
            rows.append(
                {
                    "trip_id": trip.trip_id,
                    "stop_sequence": i,
                    "stop_id": visit.stop_id.removeprefix("A:"),
                    "arr_s": visit.arrival_s,
                    "dep_s": visit.departure_s,
                    "t_s": following.arrival_s - visit.departure_s if following else 0,
                    "to_stop": following.stop_id.removeprefix("A:")
                    if following
                    else None,
                }
            )
    added_ids = tuple(t.trip_id for t in extra)
    target = assign_added_blocks(
        _merge_added(original, trips, rows), added_ids, MIN_TURN_MIN * 60
    )
    resources = resource_record(target, added_ids)
    if resources["blocks"] != 2 or not np.isclose(
        resources["occupied_hours"], expected_hours
    ):
        raise ValueError("Przeniesienie oferty do DES zmieniło obiegi lub koszt")
    return target


def _route_positions(table, network):
    positions = []
    for trip in table.trips:
        trip_id = trip.trip_id.removeprefix("A:")
        row = network.trips.loc[trip_id]
        ids = np.arange(row.row_start, row.row_start + row.n_rows, dtype=int)
        times = network.stop_times.iloc[ids]
        if tuple(times.stop_id) != tuple(
            v.stop_id.removeprefix("A:") for v in trip.stops
        ) or not np.allclose(
            times[["arr_s", "dep_s"]].to_numpy() + network.day_start,
            [(v.arrival_s, v.departure_s) for v in trip.stops],
            atol=1e-6,
            rtol=0,
        ):
            raise ValueError(f"Inny rozkład w DES i wyszukiwaniu podróży: {trip_id}")
        positions.append(ids)
    return positions


def _actual_timetable(table, positions, delays):
    trips, clocks = [], {}
    for trip, indexes in zip(table.trips, positions, strict=True):
        stops = tuple(
            _shift(visit, delays[i])
            for visit, i in zip(trip.stops, indexes, strict=True)
        )
        for before, after in zip(trip.stops, stops, strict=True):
            for event, planned, actual in (
                ("arr", before.arrival_s, after.arrival_s),
                ("dep", before.departure_s, after.departure_s),
            ):
                key = (trip.trip_id, before.stop_id, planned, event)
                if clocks.setdefault(key, actual) != actual:
                    raise ValueError(f"Niejednoznaczny czas przystankowy: {key}")
        trips.append(replace(trip, stops=stops))
    return replace(table, trips=tuple(trips)), clocks


def _query_set(midnight, standard, relations):
    return {
        (origin, destination, minute): (
            standard[origin],
            standard[destination],
            midnight + minute * 60,
        )
        for a, b in relations
        for origin, destination in ((a, b), (b, a))
        for minute in MINUTES
    }


def _select_coordinated_235(candidates, reference, score):
    reference_trips, reference_hours, reference_offset = reference
    audit, scores = [], {}
    for offset, trips, hours in candidates:
        if len(trips) != len(reference_trips) or not np.isclose(
            hours, reference_hours, atol=1e-9, rtol=0
        ):
            continue
        missing, total_s = score(offset, trips)
        # Przy identycznym wyniku zachowujemy godziny wzmocnienia referencyjnego.
        scores[offset] = (
            (missing, total_s, offset != reference_offset, offset),
            trips,
            hours,
        )
        audit.append(
            {
                "offset_min": offset,
                "added_trips": len(trips),
                "occupied_hours": hours,
                "missing_connections": missing,
                "sum_travel_s": total_s,
                "reference": offset == reference_offset,
            }
        )
    if reference_offset not in scores:
        raise ValueError("Brak oferty referencyjnej 235 w zbiorze dopuszczalnych faz")
    offset = min(scores, key=lambda candidate: scores[candidate][0])
    _, trips, hours = scores[offset]
    return (trips, hours, offset), [
        {**row, "selected": row["offset_min"] == offset} for row in audit
    ]


def _coordination_score(table, walking, queries, added):
    limits = replace(LIMITS, transfer_buffer_s=PLANNING_TRANSFER_S)
    router = JourneyRouter(replace(table, trips=table.trips + added), walking)
    times = [router.find(*query, limits).total_s for query in queries.values()]
    found = [value for value in times if value is not None]
    return len(times) - len(found), sum(found)


def _prep_day(day, archive, scope):
    with TemporaryDirectory(prefix="krakbus-libertow-gtfs-") as folder:
        (Path(folder) / archive.name).symlink_to(archive.resolve())
        idx = index_schedule(load_schedule(Path(folder)))
    original = build_network(idx, day.isoformat(), TZ.key)
    del idx
    relations = MAKI_RELATIONS if scope != "corridor" else RELATIONS
    endpoints = None
    if scope != "corridor":
        endpoints = {
            sid for pair in relations for group in pair for sid in PLATFORMS[group]
        }
    table = _load_timetable(day, archive, endpoint_ids=endpoints)
    standard, walking = _walking(table)
    queries = _query_set(original.day_start, standard, relations)
    patterns = _build_patterns(table.trips)
    offers = _make_offers(day, table, patterns=patterns)
    coordination = []
    if scope == COORDINATION_SCOPE:
        selected, coordination = _select_coordinated_235(
            _extra_235_offers(day, patterns),
            offers["dodatkowe_235"],
            lambda _, trips: _coordination_score(table, walking, queries, trips),
        )
        offers = {COORDINATED_OFFER: selected}
    plans = {}
    for offer, (added, hours, _) in offers.items():
        net = _add_to_network(original, added, hours) if added else original
        full = replace(table, trips=table.trips + added)
        router = JourneyRouter(full, walking)
        nominal = {key: router.find(*query, LIMITS) for key, query in queries.items()}
        plans[offer] = net, full, _route_positions(full, net), nominal
    return original, walking, queries, plans, coordination


def _seed_results(original, walking, queries, plans, model, seed):
    actual_seed = CalibrationContext.day_seed(seed, original.service_date)
    noise = draw_noise(original, model, actual_seed)
    base = run_chronological(original, np.arange(len(original.trips)), noise, model, {})
    bank_net = plans.get("nowa_linia", (original,))[0]
    horizon = max(
        net.stop_times[["arr_s", "dep_s"]].max().max() for net, *_ in plans.values()
    )
    bank = extend_base_noise(original, noise, bank_net, model, actual_seed, horizon)
    keys = ["trip_id", "stop_sequence"]
    old_keys = pd.MultiIndex.from_frame(original.stop_times[keys])
    rows, audits = [], []
    for offer, (net, table, positions, nominal) in plans.items():
        mapped = pd.MultiIndex.from_frame(net.stop_times[keys]).get_indexer(old_keys)
        if (mapped < 0).any():
            raise ValueError("Brak przystanków oryginalnych kursów w wariancie")
        for donor in ("235", "233") if offer == "nowa_linia" else ("-",):
            variant_model = model
            if donor != "-":
                variant_model = replace(
                    model, routes=model.routes | {NEW_ROUTE: model.routes[donor]}
                )
            delays = base
            if offer != "bazowy":
                variant_noise = remap_new_line_noise(
                    original,
                    bank,
                    net,
                    variant_model,
                    actual_seed,
                    bank_network=bank_net,
                )
                delays = run_chronological(
                    net, np.arange(len(net.trips)), variant_noise, variant_model, {}
                )
            audit = audit_trajectory(net, delays, variant_model)
            error = float(np.max(np.abs(delays[mapped] - base)))
            if error > 1e-6:
                raise ValueError("Wariant zmienił trajektorię pierwotnego kursu")
            label = {
                "date": original.service_date,
                "seed": seed,
                "variant": offer,
                "donor": donor,
            }
            audits.append({**label, **audit, "original_error_s": error})
            actual, clocks = _actual_timetable(table, positions, delays)
            router = JourneyRouter(actual, walking)
            for (a, b, minute), query in queries.items():
                journey = nominal[a, b, minute]
                found = router.find(*query, LIMITS)
                rows.append(
                    {
                        **label,
                        "origin": a,
                        "destination": b,
                        "start_min": minute,
                        "planned_total_s": journey.total_s,
                        "realized_total_s": found.total_s,
                        "planned_transfers": journey.transfers
                        if journey.total_s is not None
                        else None,
                        "realized_transfers": found.transfers
                        if found.total_s is not None
                        else None,
                        "planned_outcome": _planned_outcome(
                            journey, clocks, TRANSFER_S
                        ),
                    }
                )
    return {
        "journeys.parquet": pd.DataFrame(rows),
        "audit.parquet": pd.DataFrame(audits),
    }


def main():
    """Uruchamia wznawialny pilotaż na trzech dobach i wskazanej liczbie ziaren SELECT."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/final-v1-extended-test"
    )
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replications", type=int, default=10)
    parser.add_argument(
        "--scope",
        choices=("corridor", "mpk-maki", COORDINATION_SCOPE),
        default="corridor",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    decision = yaml.safe_load(args.decision.read_text())
    if not 1 <= args.replications <= len(decision["seeds"]):
        parser.error("Liczba powtórzeń musi się mieścić w zamrożonej liście ziaren")
    frozen = args.root / "selected-model"
    chosen_hash = sha256(frozen / "snapshot.json")
    if (
        decision["chosen_des_variant"] != "m3"
        or chosen_hash != decision["selected_model_snapshot_sha256"]
    ):
        raise ValueError("Nie jest to pełny DES wybrany na SELECT")
    verify_snapshot(frozen)
    registry_path = frozen / "models"
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != decision["registry_sha256"]:
        raise ValueError("Rejestr parametrów ma inną sumę niż wybrany model")
    registry = ModelRegistry.load(registry_path)
    seeds = decision["seeds"][: args.replications]
    dates = tuple(d.isoformat() for d in DATES)
    archives = [args.root / "raw-inputs/static" / name for name in ARCHIVES]
    raw = json.loads((args.root / "raw-inputs/snapshot.json").read_text())["files"]
    archive_hashes = {path.name: sha256(path) for path in archives}
    if any(
        raw.get(f"static/{name}") != digest for name, digest in archive_hashes.items()
    ):
        raise ValueError("Archiwum GTFS różni się od zamrożonej wersji")
    cohort = verify_snapshot(args.root / "cohort-inputs")["metadata"]["cohorts"]
    if not set(dates) <= set(cohort["test"]):
        raise ValueError("Doby Libertowa muszą należeć do zwykłego TEST")
    with exclusive_run(args.output):
        open_run(
            args.output,
            {
                "kind": "libertow-des-v1",
                "scope": args.scope,
                "model": chosen_hash,
                "seeds": seeds,
                "dates": dates,
                "transfer_s": TRANSFER_S,
                "planning_transfer_s": PLANNING_TRANSFER_S
                if args.scope == COORDINATION_SCOPE
                else None,
                "start_minutes": MINUTES,
                "archives": archive_hashes,
                "runtime": runtime_fingerprint(
                    ROOT,
                    extra_files=(
                        "tools/journeys/compare_libertow_des.py",
                        "tools/journeys/compare_libertow_offers.py",
                    ),
                ),
            },
            resume=True,
        )
        for day, archive in zip(DATES, archives, strict=True):
            pending = [
                seed
                for seed in seeds
                if not completed_partition(args.output, f"{day}-s{seed}")
            ]
            if not pending:
                continue
            original, walking, queries, plans, coordination = _prep_day(
                day, archive, args.scope
            )
            if coordination and not completed_partition(args.output, f"plan-{day}"):
                write_partition(
                    args.output,
                    f"plan-{day}",
                    {"candidates.parquet": pd.DataFrame(coordination)},
                )
            cfg, origins = registry.resolve(sorted(original.trips.route_id.unique()))
            if any(origins.get(route) != "route" for route in ("235", "233")):
                raise ValueError("Brak indywidualnie dopasowanego modelu 235 lub 233")
            for seed in pending:
                tables = _seed_results(
                    original, walking, queries, plans, cfg.model, seed
                )
                write_partition(args.output, f"{day}-s{seed}", tables)
                logger.info("Libertów %s, ziarno %d ukończone", day, seed)


if __name__ == "__main__":
    main()
