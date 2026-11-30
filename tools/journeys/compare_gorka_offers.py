"""Porównuje rozkłady do Parku Wodnego i Czyżyn w pilotażu Górki Narodowej."""

import argparse
import json
from bisect import bisect_left
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from datetime import date, datetime, time
from itertools import pairwise, product
from math import ceil
from pathlib import Path

import pandas as pd
from shapely import LineString, Point, STRtree

from krakbus.journeys.gtfs import load_feed
from krakbus.journeys.inputs import file_sha
from krakbus.journeys.models import Limits, Timetable, Trip, WalkLink
from krakbus.journeys.router import JourneyRouter
from krakbus.journeys.walk_audit import audit_osm_walks
from krakbus.journeys.walking import WalkingNetwork
from krakbus.viz.geo import to_xz
from tools.journeys.compare_libertow_offers import TZ, _day_start, _section, _shift

DAYS = tuple(date(2026, 11, day) for day in (13, 14, 15))
GORKA, MISTRZEJOWICE, CZYZYNY = "A:17706", "A:13708", "M:1884"
PARK, BAREI_OUT, BAREI_BACK = "A:18457", "A:7493", "A:7444"
DESTINATIONS = {"Park Wodny": PARK, "Czyżyny Dworzec": "A:8710"}
ORIGINS = {
    "Górka Narodowa P+R": GORKA,
    "Papierni Prądnickich": "A:17576",
    "Os. Gotyk": "A:17552",
    "ks. Meiera": "A:18334",
}
POINTS = ORIGINS | DESTINATIONS
RELATIONS = tuple(
    pair for a in ORIGINS for b in DESTINATIONS for pair in ((a, b), (b, a))
)
PATHS = {
    "b-e": (BAREI_OUT, "A:9375"),
    "b-t": (BAREI_OUT, "T:stop_17_40"),
    "b-w": (BAREI_BACK, "A:7445"),
    "b-n": (BAREI_BACK, BAREI_OUT),
    "b-tw": (BAREI_BACK, "T:stop_17_39"),
    "p-b": ("A:18462", PARK),
    "p-t1": ("T:stop_16_37", PARK),
    "p-t2": ("T:stop_16_38", PARK),
}
BOUNDS = (50.066, 19.946, 50.113, 20.028)
MINUTES = range(16 * 60, 22 * 60, 5)
HEADWAY_MIN = 30
TURNAROUND_S = 360
LIMITS = Limits(1.25, 600, 600, 500, 1500, 1, 30, 60, 90 * 60)


def _load(item):
    key, path = item
    return key, load_feed(
        path,
        key[0],
        datetime.combine(DAYS[0], time(), TZ),
        datetime(2026, 11, 16, 1, tzinfo=TZ),
        allow_driver_request=True,
    )


def _path_distance(path, start, end, stops, maximum_snap=15):
    """Sprawdza końce trasy i dolicza przyłączenia do położenia słupków [m]."""
    raw = json.loads(path.read_text())
    if raw["code"] != "Ok" or len(raw["waypoints"]) != 2:
        raise ValueError(f"Niepoprawna ścieżka: {path}")
    for point, sid in zip(raw["waypoints"], (start, end), strict=True):
        lon, lat = point["location"]
        stop = stops[sid]
        if (
            Point(to_xz(lat, lon)).distance(Point(to_xz(stop.lat, stop.lon)))
            > maximum_snap
        ):
            raise ValueError(f"Ścieżka nie trafia w słupek {sid}: {path}")
    return ceil(
        raw["routes"][0]["distance"] + sum(w["distance"] for w in raw["waypoints"])
    )


def _walking(stops, data):
    source = json.loads((data / "piesze-20261115/osm.json").read_text())
    # Pilotaż dopuszcza także publiczne drogi lokalne bez osobno naniesionego chodnika.
    for obj in source["elements"]:
        tags = obj.get("tags", {})
        if (
            obj["type"] == "way"
            and tags.get("highway")
            in {"residential", "living_street", "service", "unclassified", "path"}
            and tags.get("access", "yes") in {"yes", "permissive", "designated"}
            and "foot" not in tags
            and tags.get("sidewalk") != "separate"
            and tags.get("motorroad") != "yes"
        ):
            tags["foot"] = "yes"
    audit = audit_osm_walks(source)
    graph = audit["candidate_graph"]
    links = [WalkLink(**row) for row in graph["links"]]
    edges = {(edge.from_node, edge.to_node) for edge in links}
    pairs = sorted({tuple(sorted(edge)) for edge in edges})
    xy = {key: to_xz(*coord) for key, coord in audit["coordinates"].items()}
    segments = [LineString([xy[a], xy[b]]) for a, b in pairs]
    index = STRtree(segments)
    shared = defaultdict(list)
    south, west, north, east = BOUNDS
    for sid, stop in stops.items():
        if not (south <= stop.lat <= north and west <= stop.lon <= east):
            continue
        if stop.code:
            shared[stop.code].append(sid)
        pt = Point(to_xz(stop.lat, stop.lon))
        i = int(index.nearest(pt))
        a, b = pairs[i]
        segment = segments[i]
        offset = pt.distance(segment)
        if offset > 40:
            continue
        fraction = segment.project(pt)
        for start, end, before in [(a, b, fraction), (b, a, segment.length - fraction)]:
            if (start, end) in edges:
                links.extend(
                    [
                        WalkLink(start, sid, before + offset),
                        WalkLink(sid, end, segment.length - before + offset),
                    ]
                )
    for group in shared.values():
        for a in group:
            for b in group:
                if a == b:
                    continue
                p, q = stops[a], stops[b]
                separation = Point(to_xz(p.lat, p.lon)).distance(
                    Point(to_xz(q.lat, q.lon))
                )
                if separation <= 4:
                    links.append(WalkLink(a, b, separation))

    measured = []
    for name, (a, b) in PATHS.items():
        for index, (start, end) in enumerate(((a, b), (b, a)), 1):
            file = data / f"path-{name}-{index}.json"
            distance = _path_distance(file, start, end, stops)
            measured.append(WalkLink(start, end, distance))

    nodes = set(graph["nodes"]) | set(stops)
    walking = WalkingNetwork(nodes, links + measured)
    reverse = WalkingNetwork(
        nodes,
        [
            WalkLink(link.to_node, link.from_node, link.distance_m)
            for link in links + measured
        ],
    )
    endpoints = set(POINTS.values())
    nearby = set().union(
        *(
            g.distances(p, LIMITS.access_limit_m)
            for g in (walking, reverse)
            for p in endpoints
        )
    )
    return walking, nearby & stops.keys(), measured


def _join(before, after, connection_s):
    """Łączy dwa profile względne, zachowując jeden postój na wspólnym słupku."""
    last = before[-1]
    started = last.arrival_s + connection_s
    later = tuple(_shift(visit, started) for visit in after)
    if last.stop_id != later[0].stop_id:
        return (
            *before[:-1],
            replace(last, pickup=True),
            replace(later[0], dropoff=True),
            *later[1:],
        )
    seam = replace(last, departure_s=later[0].departure_s, pickup=True, dropoff=True)
    return (*before[:-1], seam, *later[1:])


def _patterns(trips, outbound_s, inbound_s):
    start = _section(trips, "A:128", GORKA, "A:10323")
    back = _section(trips, "A:128", BAREI_BACK, GORKA)
    east = _section(trips, "A:139", "A:9375", "A:18414")
    west = _section(trips, "A:139", "A:18479", PARK)
    entrance = _section(trips, "A:183", "A:18414", MISTRZEJOWICE)
    exit_loop = _section(trips, "A:183", MISTRZEJOWICE, "A:18479")
    short = (
        _join(_join(start, east, outbound_s), entrance, 0),
        _join(_join(exit_loop, west, 0), back, inbound_s),
    )
    extended = (
        _join(start, _section(trips, "M:152", "M:3532", CZYZYNY), outbound_s),
        _join(_section(trips, "M:152", CZYZYNY, "M:3547"), back, inbound_s),
    )
    return {"przez_park": short, "do_czyzyn": extended}


def _fleet(trips):
    """Liczy dodatkowe obiegi z co najmniej 6 min obrotu na tej samej pętli."""
    blocks = []
    for trip in sorted(trips, key=lambda t: (t.stops[0].departure_s, t.trip_id)):
        start = trip.stops[0]
        eligible = [
            block
            for block in blocks
            if block[-1].stops[-1].stop_id == start.stop_id
            and block[-1].stops[-1].arrival_s + TURNAROUND_S <= start.departure_s
        ]
        if eligible:
            latest = max(eligible, key=lambda b: b[-1].stops[-1].arrival_s)
            latest.append(trip)
        else:
            blocks.append([trip])
    seconds = sum(b[-1].stops[-1].arrival_s - b[0].stops[0].departure_s for b in blocks)
    return len(blocks), seconds / 3600


def _offer(day, name, patterns):
    options = []
    midnight = _day_start(day)
    for phase in range(0, HEADWAY_MIN, 5):
        trips = tuple(
            Trip(
                f"variant:{name}:{day}:{direction}:{minute}",
                f"variant:{name}",
                day,
                tuple(_shift(v, midnight + 60 * (minute + shift)) for v in pattern),
            )
            for direction, pattern in enumerate(patterns)
            for shift in (phase if direction else 0,)
            for minute in range(15 * 60, 23 * 60, HEADWAY_MIN)
        )
        options.append((*_fleet(trips), phase, trips))
    buses, hours, phase, trips = min(options, key=lambda option: option[:3])
    return trips, {
        "variant": name,
        "buses": buses,
        "hours": hours,
        "phase_min": phase,
        "trips": len(trips),
        "outbound_min": patterns[0][-1].arrival_s / 60,
        "inbound_min": patterns[1][-1].arrival_s / 60,
    }


def _transfer_times(trips, walking, day):
    """Zbiera planowe przesiadki na 128 oraz na 138, 139 i 152 w obu kierunkach."""
    feeders, onward, returns, to_gorka = [], [], [], []
    for trip in trips:
        if trip.route_id == "A:128":
            feeders.extend(
                (v.arrival_s, trip.trip_id)
                for v in trip.stops
                if v.stop_id == BAREI_OUT and v.dropoff
            )
            to_gorka.extend(
                (v.departure_s, trip.trip_id)
                for v in trip.stops
                if v.stop_id == BAREI_BACK and v.pickup
            )
        if trip.route_id in {"A:138", "A:139", "M:152"}:
            onward.extend(
                v.departure_s
                for v in trip.stops
                if v.stop_id in {"A:9375", "M:3532"} and v.pickup
            )
            returns.extend(
                (v.arrival_s, v.stop_id)
                for v in trip.stops
                if v.stop_id in {BAREI_OUT, "A:7445", "M:3533"} and v.dropoff
            )
    origin = _day_start(day)
    min_s, max_s = origin + 19 * 3600, origin + 22 * 3600

    def walk_seconds(a, b):
        d = walking.distances(a, LIMITS.transfer_limit_m)[b]
        return d / LIMITS.walking_speed_m_s + LIMITS.transfer_buffer_s

    go = [
        (a, walk_seconds(BAREI_OUT, "A:9375"), tid)
        for a, tid in feeders
        if min_s <= a < max_s
    ]
    back = [
        (a, walk_seconds(stop, BAREI_BACK)) for a, stop in returns if min_s <= a < max_s
    ]
    return go, sorted(onward), back, sorted(to_gorka)


def _waits(arrivals, departures):
    for arrival, walk in arrivals:
        idx = bisect_left(departures, arrival + walk)
        if idx == len(departures):
            yield LIMITS.horizon_s
        else:
            yield min(LIMITS.horizon_s, departures[idx] - arrival)


def _transfer_score(transfers, offsets):
    out, back = [], []
    for (go, onward, returns, north), shifts in zip(transfers, offsets, strict=True):
        out.extend(
            _waits([(a + shifts.get(tid, 0), walk) for a, walk, tid in go], onward)
        )
        to_gorka = sorted(d + shifts.get(tid, 0) for d, tid in north)
        back.extend(_waits(returns, to_gorka))
    if not out or not back:
        raise ValueError("Brak przesiadek w jednym z kierunków")
    return {
        "east_min": sum(out) / (60 * len(out)),
        "west_min": sum(back) / (60 * len(back)),
        "east_n": len(out),
        "west_n": len(back),
    }


def _scores(transfers):
    transfers = tuple(transfers)
    for shift in range(-5, 6):
        offsets = [
            {tid: shift * 60 for _, _, tid in go}
            | {tid: shift * 60 for _, tid in north}
            for go, _, _, north in transfers
        ]
        yield {"shift_min": shift, **_transfer_score(transfers, offsets)}


def _shift_128(trips, offsets):
    return tuple(
        replace(trip, stops=tuple(_shift(v, offsets[trip.trip_id]) for v in trip.stops))
        if trip.trip_id in offsets
        else trip
        for trip in trips
    )


def _block_keys(path):
    """Zwraca identyfikatory osobnych obiegów 128, zgodne ze schematem GTFS."""
    from zipfile import ZipFile

    with ZipFile(path) as archive:
        trips = pd.read_csv(archive.open("trips.txt"), dtype=str, keep_default_na=False)
    shifted = trips.loc[trips.route_id.eq("128"), "block_id"]
    if (
        shifted.empty
        or shifted.eq("").any()
        or trips.loc[trips.block_id.isin(shifted), "route_id"].ne("128").any()
    ):
        raise ValueError("Brak wyłącznych obiegów linii 128")
    return {
        f"A:{v.trip_id}": (v.service_id, v.block_id)
        for v in trips.loc[trips.route_id.eq("128")].itertuples()
    }


def _retime_blocks(blocks, day, east_min, west_min):
    """Sprawdza przesunięcia wewnątrz obiegów. None oznacza niewykonalny rozkład."""
    origin = _day_start(day)
    start, end = origin + 19 * 3600, origin + 22 * 3600
    offsets = {}
    for block in blocks:
        for trip in block[1:-1]:
            for stop in trip.stops:
                if (
                    start <= stop.arrival_s < end
                    and stop.stop_id == BAREI_OUT
                    and east_min
                ):
                    offsets[trip.trip_id] = east_min * 60
                if (
                    start <= stop.departure_s < end
                    and stop.stop_id == BAREI_BACK
                    and west_min
                ):
                    offsets[trip.trip_id] = west_min * 60
        for a, b in pairwise(block):
            gap = b.stops[0].departure_s - a.stops[-1].arrival_s
            new_gap = gap + offsets.get(b.trip_id, 0) - offsets.get(a.trip_id, 0)
            # Zachowujemy co najmniej 6 min obrotu tam, gdzie rozkład miał taki zapas.
            # Krótsza przerwa w bazie może pozostać, o ile nie skracamy jej dalej.
            if new_gap < min(gap, TURNAROUND_S):
                return None
    return offsets


def _retime(daily, transfers, keys):
    blocks = {}
    for day, table in daily.items():
        by_key = defaultdict(list)
        for trip in table.trips:
            if trip.route_id == "A:128":
                by_key[keys[trip.trip_id]].append(trip)
        blocks[day] = [
            sorted(trips, key=lambda t: t.stops[0].departure_s)
            for trips in by_key.values()
        ]

    candidates, best = [], None
    for east, west in product(range(-5, 6), repeat=2):
        shifts = [_retime_blocks(blocks[day], day, east, west) for day in daily]
        if any(day is None for day in shifts):
            continue
        scores = _transfer_score(transfers, shifts)
        edited = sum(map(len, shifts))
        priority = (
            scores["east_min"] + scores["west_min"],
            edited,
            abs(east) + abs(west),
        )
        row = {
            "shift_east_min": east,
            "shift_west_min": west,
            "trips_shifted": edited,
            **scores,
        }
        candidates.append(row)
        if best is None or priority < best[0]:
            best = priority, row, dict(zip(daily, shifts, strict=True))
    return candidates, best[1], best[2]


def _evaluate(task):
    day, schedules, walking, stops, rules = task
    rows = []
    midnight = _day_start(day)
    for variant, planned in schedules.items():
        router = JourneyRouter(Timetable(planned, stops, rules), walking)
        for origin, dest in RELATIONS:
            for minute in MINUTES:
                j = router.find(
                    POINTS[origin], POINTS[dest], midnight + minute * 60, LIMITS
                )
                rows.append(
                    {
                        "date": day,
                        "variant": variant,
                        "origin": origin,
                        "destination": dest,
                        "start_min": minute,
                        "total_min": None if j.total_s is None else j.total_s / 60,
                        "walk_min": j.walk_s / 60,
                        "wait_min": j.wait_s / 60,
                        "transfers": j.transfers,
                        "uses_added": any(
                            leg.route_id.startswith("variant:") for leg in j.legs
                        ),
                    }
                )
    return rows


def _prepare(bus, inputs):
    paths = {
        "A": bus,
        "T": inputs / "gtfs-tram-20261113.zip",
        "MF": inputs / "gtfs-mobilis-20261112.zip",
        "MW": inputs / "gtfs-mobilis-20261114.zip",
    }
    with ProcessPoolExecutor(max_workers=4) as pool:
        tables = dict(pool.map(_load, paths.items()))
    stops = {
        sid: stop for table in tables.values() for sid, stop in table.stops.items()
    }
    walking, nearby, links = _walking(stops, inputs)
    # Dodatkowe 30 s przy złączeniu profili uwzględnia zatrzymanie na słupku i rezerwę na skręt.
    seams = []
    for key, start, end in [
        ("seam-out", "A:10323", "A:9375"),
        ("seam-in", PARK, BAREI_BACK),
    ]:
        path = inputs / f"path-{key}-1.json"
        distance = _path_distance(path, start, end, stops, maximum_snap=30)
        duration = json.loads(path.read_text())["routes"][0]["duration"]
        seams.append((key, distance, ceil((duration + 30) / 30) * 30))
    daily = {
        day: Timetable(
            tuple(
                trip
                for label in ("A", "T", "MF" if day.day == 13 else "MW")
                for trip in tables[label].trips
                if trip.service_date == day
            ),
            stops,
            tuple(
                rule
                for label in ("A", "T", "MF" if day.day == 13 else "MW")
                for rule in tables[label].transfer_rules
            ),
        )
        for day in DAYS
    }
    files = [
        *paths.values(),
        inputs / "piesze-20261115/osm.json",
        *sorted(inputs.glob("path-*.json")),
    ]
    return daily, walking, nearby, links, seams, files


def _day_offers(day, table, nearby, seams, offsets):
    retained = tuple(
        trip for trip in table.trips if any(v.stop_id in nearby for v in trip.stops)
    )
    offers = {"bazowy": retained, "zgrana_128": _shift_128(retained, offsets)}
    resources = []
    for name, pattern in _patterns(table.trips, seams[0][2], seams[1][2]).items():
        added, cost = _offer(day, name, pattern)
        resources.append({"date": day, **cost})
        offers[name] = retained + added
    return offers, resources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bus", required=True, type=Path)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True)
    daily, walking, nearby, links, seams, files = _prepare(args.bus, args.inputs)
    keys = _block_keys(args.bus)
    transfers = [
        _transfer_times(table.trips, walking, day) for day, table in daily.items()
    ]
    scores = list(_scores(transfers))
    targeted, selected, offsets = _retime(daily, transfers, keys)
    pd.DataFrame(scores).to_csv(args.output / "transfer-shifts.csv", index=False)
    pd.DataFrame(targeted).to_csv(
        args.output / "transfer-shifts-targeted.csv", index=False
    )
    pd.DataFrame(
        [
            {"date": day, "trip_id": tid, "shift_min": shift / 60}
            for day, trips in offsets.items()
            for tid, shift in trips.items()
        ],
        columns=["date", "trip_id", "shift_min"],
    ).to_csv(args.output / "retimed-trips.csv", index=False)
    pd.DataFrame(links).to_csv(args.output / "walks.csv", index=False)
    pd.DataFrame(seams, columns=["segment", "distance_m", "time_s"]).to_csv(
        args.output / "seams.csv", index=False
    )
    tasks, resources = [], []
    for day, table in daily.items():
        offers, costs = _day_offers(day, table, nearby, seams, offsets[day])
        resources.extend(costs)
        tasks.append((day, offers, walking, table.stops, table.transfer_rules))
    pd.DataFrame(resources).to_csv(args.output / "resources.csv", index=False)
    print(
        f"Przesunięcie 128: {selected['shift_east_min']}/{selected['shift_west_min']} min. Liczę podróże w {len(tasks)} dobach.",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=3) as pool:
        rows = [row for day_rows in pool.map(_evaluate, tasks) for row in day_rows]
    columns = ["date", "variant", "origin", "destination", "start_min"]
    result = pd.DataFrame(rows)
    if (
        len(result) != len(DAYS) * 4 * len(RELATIONS) * len(MINUTES)
        or result[columns].duplicated().any()
    ):
        raise ValueError("Niepełna lub powtórzona siatka podróży")
    result.to_csv(args.output / "journeys.csv", index=False)
    manifest = {
        "retiming_128": selected,
        "sources": {str(p): file_sha(p) for p in files},
    }
    (args.output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
