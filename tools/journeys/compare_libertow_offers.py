"""Porównuje trzy planowe oferty dla Libertowa przed symulacją DES."""

import argparse
import csv
import json
from bisect import bisect_left
from collections import Counter
from dataclasses import replace
from datetime import date, datetime, time
from itertools import pairwise
from pathlib import Path
from statistics import median
from zoneinfo import ZoneInfo

from krakbus.journeys.gtfs import load_feed
from krakbus.journeys.models import Limits, StopTime, Trip, WalkLink
from krakbus.journeys.router import JourneyRouter
from krakbus.journeys.walking import WalkingNetwork

TZ = ZoneInfo("Europe/Warsaw")
DATES = (date(2026, 11, 13), date(2026, 11, 14), date(2026, 11, 15))
BASE_ROUTES = {"A:204", "A:233", "A:235"}
BOREK, MAKI = "A:13062", "A:13065"
KORABNIKI_01, KORABNIKI_03 = "A:10753", "A:17330"
SASIEDZKA = "A:18207"
PLATFORMS = {
    "Libertów Szkoła": ("A:10732", "A:10733"),
    "Libertów Droga do Sidziny": ("A:12224", "A:12221"),
    "Borek Fałęcki": (BOREK, "A:13447"),
    "Czerwone Maki P+R": (MAKI, "A:11951"),
    "Skawina Korabniki": (KORABNIKI_01, KORABNIKI_03),
}
RELATIONS = (
    ("Libertów Szkoła", "Czerwone Maki P+R"),
    ("Libertów Droga do Sidziny", "Czerwone Maki P+R"),
    ("Libertów Szkoła", "Borek Fałęcki"),
    ("Libertów Droga do Sidziny", "Borek Fałęcki"),
    ("Borek Fałęcki", "Czerwone Maki P+R"),
)
MIN_TURN_MIN = 6
JOIN_S = 120
TRANSFER_MIN = (2, 5, 8)
HEADWAYS_MIN = {"nowa_linia": 50, "dodatkowe_235": 40}
START_MINUTES = (*range(6 * 60, 9 * 60, 5), *range(15 * 60, 19 * 60, 5))


def _day_start(day):
    return datetime.combine(day, time.min, TZ).timestamp()


def _section(trips, route_id, first, last):
    pieces = []
    for trip in trips:
        if trip.route_id != route_id:
            continue
        for idx, visit in enumerate(trip.stops):
            if visit.stop_id == first:
                end = next(
                    (
                        i
                        for i in range(idx + 1, len(trip.stops))
                        if trip.stops[i].stop_id == last
                    ),
                    None,
                )
                if end is not None:
                    pieces.append(trip.stops[idx : end + 1])
    keys = [tuple((s.stop_id, s.pickup, s.dropoff) for s in piece) for piece in pieces]
    if not keys:
        raise ValueError(f"Brak przebiegu {route_id}: {first} -> {last}")
    pattern = Counter(keys).most_common(1)[0][0]
    # Gdy na Maki przypadają dwa słupki jednego kursu, porównujemy tę samą
    # sekwencję słupków i czasy liczone od rzeczywistego miejsca odjazdu.
    selected = [
        piece for piece, key in zip(pieces, keys, strict=True) if key == pattern
    ]
    profile = []
    for i, (stop_id, pickup, dropoff) in enumerate(pattern):
        arrival = median(p[i].arrival_s - p[0].departure_s for p in selected)
        departure = median(p[i].departure_s - p[0].departure_s for p in selected)
        if i == 0:
            arrival, pickup, dropoff = 0, True, False
        if i == len(pattern) - 1:
            departure, pickup, dropoff = arrival, False, True
        profile.append(StopTime(stop_id, arrival, departure, pickup, dropoff))
    return tuple(profile)


def _shift(visit, seconds):
    return replace(
        visit,
        arrival_s=visit.arrival_s + seconds,
        departure_s=visit.departure_s + seconds,
    )


def _join_at_korabniki(inbound, outbound, maneuver_s):
    last = inbound[-1]
    departure_s = last.arrival_s + maneuver_s
    seam = replace(last, departure_s=departure_s, pickup=True, dropoff=True)
    # Rozkład próbny ma jedną obsługę Korabnik. Czas manewru wchodzi do
    # obiegu nawet wtedy, gdy dwa odcinki referencyjne używają różnych słupków.
    return (*inbound[:-1], seam, *(_shift(s, departure_s) for s in outbound[1:]))


def _build_patterns(trips):
    borek_korabniki = _section(trips, "A:235", BOREK, KORABNIKI_03)
    korabniki_maki = _section(trips, "A:233", KORABNIKI_01, MAKI)
    maki_korabniki = _section(trips, "A:233", MAKI, KORABNIKI_03)
    korabniki_borek = _section(trips, "A:235", KORABNIKI_01, BOREK)
    return {
        "nowa_linia": (
            _join_at_korabniki(borek_korabniki, korabniki_maki, JOIN_S),
            _join_at_korabniki(maki_korabniki, korabniki_borek, JOIN_S),
        ),
        "dodatkowe_235": (
            _section(trips, "A:235", BOREK, SASIEDZKA),
            _section(trips, "A:235", SASIEDZKA, BOREK),
        ),
    }


def _two_bus_offer(
    day, variant, patterns, headway_min, turnaround_min, *, offset_min=0
):
    midnight = _day_start(day)
    route_id = "A:235" if variant == "dodatkowe_235" else "variant:libertow"
    # Pojazdy startują równocześnie z przeciwnych pętli i zamieniają się
    # kierunkami po każdym kursie. Sprawdzamy obrót oraz zgodność słupków.
    blocks = ([], [])
    for index, minute in enumerate(range(6 * 60 + offset_min, 21 * 60, headway_min)):
        for direction, pattern in enumerate(patterns):
            trip = Trip(
                f"libertow:{variant}:{day}:{direction}:{minute}",
                route_id,
                day,
                tuple(_shift(s, midnight + minute * 60) for s in pattern),
            )
            blocks[(index + direction) % 2].append(trip)
    occupied_s = 0
    for block in blocks:
        for previous, following in pairwise(block):
            ending, starting = previous.stops[-1], following.stops[0]
            if (
                ending.stop_id != starting.stop_id
                or starting.departure_s - ending.arrival_s < turnaround_min * 60
            ):
                raise ValueError(f"Brak czasu na obrót: {previous.trip_id}")
        occupied_s += block[-1].stops[-1].arrival_s - block[0].stops[0].departure_s
    return tuple(trip for block in blocks for trip in block), occupied_s / 3600


def _school_wait_s(trips, day):
    starts = [_day_start(day) + minute * 60 for minute in START_MINUTES]
    waits = []
    for platform in PLATFORMS["Libertów Szkoła"]:
        departures = sorted(
            visit.departure_s
            for trip in trips
            if trip.route_id == "A:235"
            for visit in trip.stops
            if visit.stop_id == platform and visit.pickup
        )
        if not departures or departures[-1] < starts[-1]:
            raise ValueError(
                f"Brak kursu 235 po ostatniej godzinie porównania: {platform}"
            )
        waits.extend(
            departures[bisect_left(departures, start)] - start for start in starts
        )
    return sum(waits) / len(waits)


def _trips_touching_endpoints(trips, endpoint_ids):
    # Przy najwyżej jednej przesiadce każdy użyty kurs obsługuje punkt
    # początkowy albo końcowy, niezależnie od miejsca pośredniego.
    return tuple(
        trip for trip in trips if any(s.stop_id in endpoint_ids for s in trip.stops)
    )


def _load_timetable(day, archive, *, endpoint_ids=None):
    source = load_feed(
        archive,
        "A",
        datetime.combine(day, time(3), TZ),
        datetime.combine(day, time(23, 59), TZ),
        allow_driver_request=True,
    )
    daily = tuple(t for t in source.trips if t.service_date == day)
    trips = (
        _trips_touching_endpoints(daily, endpoint_ids)
        if endpoint_ids is not None
        else tuple(t for t in daily if t.route_id in BASE_ROUTES)
    )
    stop_ids = {visit.stop_id for trip in trips for visit in trip.stops}
    return replace(
        source, trips=trips, stops={sid: source.stops[sid] for sid in stop_ids}
    )


def _walking(base):
    standard = {group: f"point:{group}" for group in PLATFORMS}
    # Pilotaż na zespołach przystanków. Bufor jest całym kosztem przejścia
    # podczas przesiadki, a dojścia poza zespołami pozostają poza próbą.
    links = [
        link
        for group, platforms in PLATFORMS.items()
        for platform in platforms
        for link in (
            WalkLink(standard[group], platform, 0),
            WalkLink(platform, standard[group], 0),
        )
    ]
    return standard, WalkingNetwork(set(base.stops) | set(standard.values()), links)


def _extra_235_offers(day, patterns):
    extra_headway = HEADWAYS_MIN["dodatkowe_235"]
    for offset in range(0, extra_headway, 5):
        added, hours = _two_bus_offer(
            day,
            "dodatkowe_235",
            patterns["dodatkowe_235"],
            extra_headway,
            MIN_TURN_MIN,
            offset_min=offset,
        )
        yield offset, added, hours


def _make_offers(day, base, *, patterns=None):
    if patterns is None:
        patterns = _build_patterns(base.trips)
    new_trips, new_hours = _two_bus_offer(
        day,
        "nowa_linia",
        patterns["nowa_linia"],
        HEADWAYS_MIN["nowa_linia"],
        MIN_TURN_MIN,
    )
    # Wzmocnienie ma możliwie równomiernie uzupełniać istniejącą ofertę
    # 235. Przesunięcie wybieramy według samego oczekiwania przy szkole.
    candidates = []
    for offset, added, hours in _extra_235_offers(day, patterns):
        if abs(hours - new_hours) <= 0.05 * new_hours:
            candidates.append(
                (_school_wait_s(base.trips + added, day), offset, added, hours)
            )
    if not candidates:
        raise ValueError(
            f"Brak wariantu wzmocnienia 235 w porównywalnym budżecie: {day}"
        )
    _, offset, extra_trips, extra_hours = min(candidates)
    return {
        "bazowy": ((), 0, None),
        "nowa_linia": (new_trips, new_hours, 0),
        "dodatkowe_235": (extra_trips, extra_hours, offset),
    }


def _compare_day(day, archive):
    base = _load_timetable(day, archive)
    standard, walking = _walking(base)
    offers = _make_offers(day, base)
    rows = []
    for variant, (added, _, _) in offers.items():
        router = JourneyRouter(replace(base, trips=base.trips + added), walking)
        for transfer_min in TRANSFER_MIN:
            limits = Limits(1.2, 0, 0, 0, 0, 1, 0, transfer_min * 60, 4 * 3600)
            for a, b in RELATIONS:
                for origin, destination in ((a, b), (b, a)):
                    for minute in START_MINUTES:
                        result = router.find(
                            standard[origin],
                            standard[destination],
                            _day_start(day) + minute * 60,
                            limits,
                        )
                        rows.append(
                            {
                                "date": day.isoformat(),
                                "variant": variant,
                                "transfer_min": transfer_min,
                                "origin": origin,
                                "destination": destination,
                                "start_min": minute,
                                "total_s": result.total_s,
                                "wait_s": result.wait_s
                                if result.total_s is not None
                                else None,
                                "transfers": result.transfers
                                if result.total_s is not None
                                else None,
                            }
                        )
    resource = [
        {
            "date": day.isoformat(),
            "variant": variant,
            "added_trips": len(added),
            "occupied_hours": hours,
            "added_buses": 2 if added else 0,
            "offset_min": offset,
        }
        for variant, (added, hours, offset) in offers.items()
    ]
    return rows, resource, base.sources


def _write_csv(path, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Uruchamia porównanie trzech ustalonych dób i zapisuje wyniki w CSV."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--gtfs-13", type=Path, required=True)
    parser.add_argument("--gtfs-19", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    journeys, resource, sources = [], [], {}
    for day, archive in zip(
        DATES, (args.gtfs_13, args.gtfs_13, args.gtfs_19), strict=True
    ):
        day_rows, day_resource, day_sources = _compare_day(day, archive)
        journeys.extend(day_rows)
        resource.extend(day_resource)
        sources[day.isoformat()] = day_sources
    _write_csv(args.output / "journeys.csv", journeys)
    _write_csv(args.output / "resources.csv", resource)
    (args.output / "sources.json").write_text(
        json.dumps(sources, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
