"""Wskaż kandydatów przyłączeń do pieszych odcinków dla S83."""

import argparse
import json
import math
from pathlib import Path

from shapely import LineString, Point, STRtree

from krakbus.journeys.inputs import file_sha


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scope", type=Path, required=True)
    parser.add_argument("--graph-audit", type=Path, required=True)
    parser.add_argument("--day", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    scope = json.loads(args.scope.read_text())
    stops = {
        sid: stop
        for key, entry in scope.items()
        if key.startswith(f"{args.day}-")
        for sid, stop in entry["stops"].items()
    }
    if not stops:
        parser.error("Brak słupków dla wskazanego dnia")
    audit = json.loads(args.graph_audit.read_text())
    coordinates = audit["coordinates"]
    # Lokalna skala w metrach wystarcza do wyszukania kandydatów do kontroli.
    metres_per_degree = math.pi * 6_371_008.8 / 180
    longitude_scale = metres_per_degree * math.cos(math.radians(50.07))

    def project(lon, lat):
        return (lon - 20) * longitude_scale, (lat - 50.07) * metres_per_degree

    pairs = sorted(
        {
            tuple(sorted((link["from_node"], link["to_node"])))
            for link in audit["candidate_graph"]["links"]
        }
    )
    points = {node: project(lon, lat) for node, (lat, lon) in coordinates.items()}
    segments = [LineString([points[a], points[b]]) for a, b in pairs]
    tree = STRtree(segments)
    result = {}
    for sid, stop in sorted(stops.items()):
        point = Point(project(stop["lon"], stop["lat"]))
        nearby = sorted(
            (point.distance(segments[i]), int(i))
            for i in tree.query(point, predicate="dwithin", distance=30)
        )
        result[sid] = {
            "stop": stop,
            "candidates": [
                {"endpoints": pairs[i], "offset_m": round(distance, 3)}
                for distance, i in nearby[:5]
            ],
        }
    with args.output.open("x") as output:
        json.dump(
            {
                "day": args.day,
                "scope_sha256": file_sha(args.scope),
                "graph_audit_sha256": file_sha(args.graph_audit),
                "routing_ready": False,
                "stops": result,
            },
            output,
            ensure_ascii=False,
        )


if __name__ == "__main__":
    main()
