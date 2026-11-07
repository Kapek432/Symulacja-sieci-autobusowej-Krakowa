"""Porównaj wybrane podróże do Areny na próbnym grafie S83."""

import argparse
import json
import math
from collections import defaultdict
from dataclasses import asdict
from itertools import pairwise
from pathlib import Path

import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.codec import read_timetable
from krakbus.journeys.inputs import file_sha, query_departure
from krakbus.journeys.models import WalkLink
from krakbus.journeys.router import JourneyRouter
from krakbus.journeys.walking import WalkingNetwork, load_limits

DAYS = ("2026-10-06", "2026-10-08", "2026-10-14")
VARIANTS = ("baseline", "new_line", "strengthening")
STUDIO = "osm:13752891115"
ARENA = "osm:3653156391"
ARENA_WALK = "osm:3654690244"
# Odcinek chodnika wewnątrz obrysu właściwego peronu. Współrzędne GTFS
# opisują słupek, ale nie są fizycznym punktem dojścia przez torowisko.
TRAM_PLATFORM_EDGES = {
    "T:stop_425_287119": ("osm:4190339232", "osm:7812161816"),
    "T:stop_957_333829": ("osm:2255635794", "osm:6899939779"),
    "T:stop_216_31929": ("osm:13372253206", "osm:13372253207"),
    "T:stop_6_12": ("osm:12419061303", "osm:5766514937"),
    "T:stop_6_13": ("osm:12419061306", "osm:5766514932"),
    "T:stop_205_12729": ("osm:13944016059", "osm:13944016060"),
}
POLITECHNIKA_STOP = "T:stop_189_7349"
PLATFORM_EXITS = {
    POLITECHNIKA_STOP: (
        "w365611993",
        {"osm:3696160154": 11.635, "osm:3696160148": 11.375},
    ),
    "T:stop_191_7729": (
        "w234039652",
        {"osm:2423437238": 25.820, "osm:2423437242": 25.817},
    ),
    "T:stop_222_35719": (
        "w233981244",
        {"osm:2992440124": 7.885, "osm:2992441537": 6.234, "osm:2992440853": 8.037},
    ),
    "T:stop_568_303229": (
        "w234041341",
        {"osm:3126102604": 37.714, "osm:3126102603": 37.760},
    ),
    "T:stop_852_324219": (
        "w234046619",
        {"osm:3021379391": 21.873, "osm:3021379398": 21.866},
    ),
}
DWORZEC_STOP = "A:17840"
DWORZEC_WALK = ("osm:282679849", "osm:3070903677")
STUDIO_WALK_S = 120
STUDIO_STOPS = ("A:10064", "A:10065", "M:2234", "M:2235")


def walking_trial(
    audit,
    candidates,
    walking_speed_m_s,
    *,
    max_offset_m=5,
    bus_anchors=None,
    platform_anchors=None,
):
    graph = audit["candidate_graph"]
    coords = audit["coordinates"]
    nodes = set(graph["nodes"]) | set(candidates)
    splits = defaultdict(list)
    links = []
    attached = {}
    bus_anchors = bus_anchors or {}
    required_bus_edges = {tuple(item["endpoints"]) for item in bus_anchors.values()}
    platforms = {
        **PLATFORM_EXITS,
        **{
            sid: (item["way"], item["exits"])
            for sid, item in (platform_anchors or {}).items()
        },
    }
    fixed_platform_edges = {
        DWORZEC_STOP: DWORZEC_WALK,
        **TRAM_PLATFORM_EDGES,
    }

    for sid, entry in candidates.items():
        if sid in platforms:
            continue
        nearby = entry["candidates"]
        if sid in bus_anchors:
            choice = bus_anchors[sid]
        elif sid in fixed_platform_edges:
            target_edge = fixed_platform_edges[sid]
            choice = next(
                (item for item in nearby if tuple(item["endpoints"]) == target_edge),
                None,
            )
            if choice is None:
                raise ValueError(f"Brak potwierdzonego odcinka przy {sid}")
        elif nearby and nearby[0]["offset_m"] <= max_offset_m:
            choice = nearby[0]
        else:
            continue
        a, b = choice["endpoints"]
        lat_a, lon_a = coords[a]
        lat_b, lon_b = coords[b]
        stop = bus_anchors.get(sid, entry["stop"])
        scale = math.cos(math.radians(50.07))
        dx, dy = (lon_b - lon_a) * scale, lat_b - lat_a
        sx, sy = (stop["lon"] - lon_a) * scale, stop["lat"] - lat_a
        norm = dx * dx + dy * dy
        fraction = min(1, max(0, (sx * dx + sy * dy) / norm)) if norm else 0
        projection = f"trial:{sid}"
        nodes.add(projection)
        splits[(a, b)].append((fraction, projection))
        splits[(b, a)].append((1 - fraction, projection))
        offset = 0 if sid in TRAM_PLATFORM_EDGES else choice["offset_m"]
        links.extend(
            [WalkLink(sid, projection, offset), WalkLink(projection, sid, offset)]
        )
        attached[sid] = choice

    for edge in graph["links"]:
        a, b, length = edge["from_node"], edge["to_node"], edge["distance_m"]
        required_bus_edges.discard(tuple(sorted((a, b))))
        cuts = sorted(splits.get((a, b), []), key=lambda cut: (cut[0], cut[1]))
        if a > b:
            cuts = sorted(cuts, key=lambda cut: (1 - cut[0], cut[1]))
            cuts.reverse()
        for (start, u), (end, v) in pairwise([(0, a), *cuts, (1, b)]):
            links.append(WalkLink(u, v, (end - start) * length))
    if required_bus_edges:
        raise ValueError("Brak zweryfikowanego odcinka autobusowego w grafie")
    # W360765706 prowadzi bezpośrednio od wejścia nr 1 do chodnika Areny.
    links.extend([WalkLink(ARENA, ARENA_WALK, 21.6), WalkLink(ARENA_WALK, ARENA, 21.6)])
    # A i M mają osobne identyfikatory tych samych dwóch słupków.
    for municipal, mobilis in (("A:10064", "M:2235"), ("A:10065", "M:2234")):
        for coordinate in ("lat", "lon"):
            if (
                candidates[municipal]["stop"][coordinate]
                != candidates[mobilis]["stop"][coordinate]
            ):
                raise ValueError("Niezgodne współrzędne słupków przy Studio")
    distance = STUDIO_WALK_S * walking_speed_m_s
    for sid in STUDIO_STOPS:
        links.extend([WalkLink(STUDIO, sid, distance), WalkLink(sid, STUDIO, distance)])
    # Dojścia wewnątrz sprawdzonych obrysów peronów do wspólnych
    # węzłów z historycznymi chodnikami.
    shared_platforms = {}
    for sid, (way, exits) in platforms.items():
        # Dwa identyfikatory mogą wskazywać ten sam punkt wspólnego peronu.
        identity = way, tuple(sorted(exits.items()))
        other = shared_platforms.setdefault(identity, sid)
        if sid != other:
            links.extend([WalkLink(sid, other, 0), WalkLink(other, sid, 0)])
        for node, distance in exits.items():
            links.extend([WalkLink(sid, node, distance), WalkLink(node, sid, distance)])
    return nodes, links, attached


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("audit", "candidates", "offers"):
        parser.add_argument(f"--{name}", required=True, type=Path)
    parser.add_argument("--day", choices=DAYS, default=DAYS[0])
    parser.add_argument("--controls", action="store_true")
    parser.add_argument("--grid", action="store_true")
    parser.add_argument("--variant", choices=VARIANTS)
    parser.add_argument("--max-offset-m", type=float, default=5)
    parser.add_argument("--bus-anchors", type=Path)
    parser.add_argument("--platform-anchors", type=Path)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--export-walking", type=Path)
    args = parser.parse_args()
    if not math.isfinite(args.max_offset_m) or not 0 <= args.max_offset_m <= 5:
        parser.error("Limit próbnego przyłączenia musi być z zakresu 0–5 m")
    if args.grid:
        config = yaml.safe_load(DEFAULT_CONFIG.read_text())["journeys"]
        departures = range(*config["window_s"], config["step_s"])
    else:
        departures = (8 * 3600, 12 * 3600, 17 * 3600)
    candidates = json.loads(args.candidates.read_text())
    if candidates["day"] != args.day or candidates["graph_audit_sha256"] != file_sha(
        args.audit
    ):
        parser.error("Kandydaci pochodzą z innego dnia lub audytu")
    audit = json.loads(args.audit.read_text())
    limits = load_limits()
    bus_anchors = (
        yaml.safe_load(args.bus_anchors.read_text()) if args.bus_anchors else {}
    )
    platform_anchors = (
        yaml.safe_load(args.platform_anchors.read_text())[args.day]
        if args.platform_anchors
        else {}
    )
    nodes, links, attached = walking_trial(
        audit,
        candidates["stops"],
        limits.walking_speed_m_s,
        max_offset_m=args.max_offset_m,
        bus_anchors=bus_anchors,
        platform_anchors=platform_anchors,
    )
    if args.export_walking:
        for variant in VARIANTS:
            offer = json.loads((args.offers / f"{args.day}-{variant}.json").read_text())
            nodes.update(offer["stops"])
        with args.export_walking.open("x") as output:
            json.dump(
                {
                    "day": args.day,
                    "routing_ready": False,
                    "audit_sha256": file_sha(args.audit),
                    "candidates_sha256": file_sha(args.candidates),
                    "bus_anchors_sha256": file_sha(args.bus_anchors)
                    if args.bus_anchors
                    else None,
                    "platform_anchors_sha256": file_sha(args.platform_anchors)
                    if args.platform_anchors
                    else None,
                    "nodes": sorted(nodes),
                    "links": [asdict(link) for link in links],
                },
                output,
            )
        return
    rows = []
    offers = {}
    starts = {"studio": STUDIO}
    if args.controls:
        starts.update(przybyszewskiego="A:7423", plac_inwalidow="A:7426")
    if not set(starts.values()) <= nodes or ARENA not in nodes:
        parser.error("Brak punktu podróży w grafie próbnym")
    relations = [
        (name, origin, destination)
        for name, start in starts.items()
        for origin, destination in ((start, ARENA), (ARENA, start))
    ]
    for variant in (args.variant,) if args.variant else VARIANTS:
        path = args.offers / f"{args.day}-{variant}.json"
        offers[variant] = file_sha(path)
        table, _ = read_timetable(path)
        graph = WalkingNetwork(nodes | set(table.stops), links)
        router = JourneyRouter(table, graph)
        for relation, origin, destination in relations:
            for departure in departures:
                journey = router.find(
                    origin,
                    destination,
                    query_departure(args.day, departure),
                    limits,
                )
                rows.append(
                    {
                        "variant": variant,
                        "origin": origin,
                        "relation": relation,
                        "destination": destination,
                        "hour": departure / 3600,
                        "departure_clock_s": departure,
                        "total_s": journey.total_s,
                        "walk_s": journey.walk_s,
                        "wait_s": journey.wait_s,
                        "ride_s": journey.ride_s,
                        "journey": asdict(journey),
                    }
                )
    with args.output.open("x") as output:
        json.dump(
            {
                "routing_ready": False,
                "purpose": "exploratory_grid" if args.grid else "exploratory_smoke",
                "day": args.day,
                "audit_sha256": file_sha(args.audit),
                "candidates_sha256": file_sha(args.candidates),
                "offer_sha256": offers,
                "attachments": attached,
                "max_offset_m": args.max_offset_m,
                "tram_platform_edges": TRAM_PLATFORM_EDGES,
                "platform_exits": PLATFORM_EXITS,
                "platform_anchors_sha256": file_sha(args.platform_anchors)
                if args.platform_anchors
                else None,
                "bus_anchors_sha256": file_sha(args.bus_anchors)
                if args.bus_anchors
                else None,
                "dworzec_access": {
                    "stop": DWORZEC_STOP,
                    "way": "w236284075",
                    "source": "user_confirmation",
                },
                "studio_access": {"duration_s": STUDIO_WALK_S, "stops": STUDIO_STOPS},
                "rows": rows,
            },
            output,
        )


if __name__ == "__main__":
    main()
