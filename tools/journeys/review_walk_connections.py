"""Sprawdź geometrię próbnych przyłączeń względem historycznych dróg OSM."""

import argparse
import json
import math
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

from shapely import LineString, Point, STRtree

from krakbus.journeys.inputs import file_sha

VEHICLE_ROADS = {
    "motorway",
    "trunk",
    "primary",
    "secondary",
    "tertiary",
    "unclassified",
    "residential",
    "service",
    "living_street",
    "motorway_link",
    "trunk_link",
    "primary_link",
    "secondary_link",
    "tertiary_link",
    "busway",
}
LEVEL_TAGS = ("level", "layer", "bridge", "tunnel", "indoor")


def review(source, connections, requested):
    ways = {}
    by_edge = defaultdict(list)
    road_ids, road_shapes = [], []
    coords = {}

    for way in source["elements"]:
        if way["type"] != "way":
            continue
        shape = [(p["lon"], p["lat"]) for p in way["geometry"]]
        tags = way.get("tags", {})
        wid = way["id"]
        ways[wid] = tags
        for node, point in zip(way["nodes"], shape, strict=True):
            coords[f"osm:{node}"] = point
        for a, b in pairwise(way["nodes"]):
            by_edge[tuple(sorted((f"osm:{a}", f"osm:{b}")))].append(wid)
        if tags.get("highway") in VEHICLE_ROADS and len(shape) > 1:
            road_ids.append(wid)
            road_shapes.append(LineString(shape))

    tree = STRtree(road_shapes)
    result = []
    for entry in requested:
        sid = entry["stop_id"]
        stop = connections["stops"][sid]["stop"]
        a, b = entry["endpoints"]
        # Projekcja zgodna z lokalną skalą użytą przy budowie grafu próbnego.
        lon_scale = math.cos(math.radians(50.07))
        start = Point(stop["lon"] * lon_scale, stop["lat"])
        segment = LineString(
            [
                (coords[a][0] * lon_scale, coords[a][1]),
                (coords[b][0] * lon_scale, coords[b][1]),
            ]
        )
        target = segment.interpolate(segment.project(start))
        connector = LineString(
            [(stop["lon"], stop["lat"]), (target.x / lon_scale, target.y)]
        )
        segment_ways = by_edge[tuple(sorted((a, b)))]
        if not segment_ways:
            raise ValueError(f"Nie znaleziono odcinka OSM dla {sid}")
        intersecting = sorted(
            {
                road_ids[i]
                for i in tree.query(connector, predicate="intersects")
                if road_ids[i] not in segment_ways
            }
        )
        result.append(
            {
                "stop_id": sid,
                "stop": stop["name"],
                "offset_m": entry["offset_m"],
                "connector_lon_lat": list(connector.coords),
                "ways": {wid: ways[wid] for wid in sorted(segment_ways)},
                "road_centerline_intersections": intersecting,
                "level_review": any(
                    any(key in ways[wid] for key in LEVEL_TAGS) for wid in segment_ways
                ),
                "decision": "review_required",
            }
        )
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("osm", "connections", "review-list", "output"):
        parser.add_argument(f"--{key}", type=Path, required=True)
    args = parser.parse_args()
    connections = json.loads(args.connections.read_text())
    day = connections["day"]
    requested = [
        entry
        for entry in json.loads(args.review_list.read_text())
        if day in entry["dates"]
    ]
    rows = review(json.loads(args.osm.read_text()), connections, requested)
    with args.output.open("x") as output:
        json.dump(
            {
                "day": day,
                "osm_sha256": file_sha(args.osm),
                "connections_sha256": file_sha(args.connections),
                "rows": rows,
            },
            output,
            indent=2,
            ensure_ascii=False,
        )


if __name__ == "__main__":
    main()
