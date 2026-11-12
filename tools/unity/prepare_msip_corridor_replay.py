"""Przygotowuje istniejący replay 179 i drogę kamery bez zmiany wierszy symulacji."""

import argparse
import hashlib
import json
import logging
import math
from collections import defaultdict, deque
from itertools import pairwise
from pathlib import Path

LOG = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/m6_city/city-m6-replay.jsonl"),
    )
    parser.add_argument(
        "--network",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/m6_city/network.json"),
    )
    parser.add_argument(
        "--out", type=Path, default=Path("unity/Assets/StreamingAssets/data/msip_179")
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    args.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for line in args.source.open():
        r = json.loads(line)
        if r.get("route_id") == "179" and 27000 <= r.get("sim_time_s", -1) <= 28800:
            rows.append(r)
    if not rows:
        raise ValueError("Brak replayu 179 w godzinach 07:30-08:00")
    rows.sort(key=lambda r: (r["t"], r["vehicle_id"]))
    payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
    (args.out / "replay.jsonl").write_bytes(payload)
    with args.source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    offset = rows[0]["sim_time_s"] - rows[0]["t"]
    meta = {
        "source": str(args.source),
        "source_sha256": digest,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "t_min": min(r["t"] for r in rows),
        "t_max": max(r["t"] for r in rows),
        "start_t": 27329 - offset,
        "local_offset_s": offset,
        "date": rows[0]["service_date"],
        "rows": len(rows),
        "tracks": len({r["vehicle_id"] for r in rows}),
    }
    source_meta = json.loads(args.source.with_suffix(".meta.json").read_text())
    for key in (
        "schema_version",
        "source",
        "run_id",
        "seed",
        "service_date",
        "gtfs",
        "origin",
        "model_variant",
        "min_travel_s",
        "scenario_pair_id",
        "scenario_name",
    ):
        if key in source_meta:
            meta[key] = source_meta[key]
    # Ścieżka pliku źródłowego ma osobny klucz; source w kontrakcie replayu to sim/obs.
    meta["source_file"] = str(args.source)
    (args.out / "replay.meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    network = json.loads(args.network.read_text())
    route = [e for e in network["segments"] if "179" in e["routes"]]
    stop_ids = {e[k] for e in route for k in ("from_stop", "to_stop")}
    stops = [s for s in network["stops"] if s["stop_id"] in stop_ids]
    xs = [x for e in route for x in e["points"][::2]]
    zs = [z for e in route for z in e["points"][1::2]]
    network_meta = dict(network["meta"])
    network_meta.update(
        routes=["179"],
        n_stops=len(stops),
        n_segments=len(route),
        bbox={"x_min": min(xs), "x_max": max(xs), "z_min": min(zs), "z_max": max(zs)},
    )
    (args.out / "network.json").write_text(
        json.dumps(
            {
                "meta": network_meta,
                "stops": stops,
                "segments": [dict(e, routes=["179"]) for e in route],
            },
            ensure_ascii=False,
        )
        + "\n"
    )
    adjacent, positions = defaultdict(list), {}
    for edge in route:
        adjacent[edge["from_stop"]].append(edge)
        positions[edge["from_stop"]] = edge["points"][:2]
        positions[edge["to_stop"]] = edge["points"][-2:]
    first = max(positions, key=lambda k: positions[k][1])
    last = min(positions, key=lambda k: positions[k][1])
    queue, previous = deque([first]), {first: None}
    while queue:
        key = queue.popleft()
        if key == last:
            break
        for edge in adjacent[key]:
            if edge["to_stop"] not in previous:
                previous[edge["to_stop"]] = (key, edge)
                queue.append(edge["to_stop"])
    if last not in previous:
        raise ValueError("Brak ciągłej drogi kamery w sieci 179")
    edges, current = [], last
    while previous[current] is not None:
        current, edge = previous[current]
        edges.append(edge)
    points = [
        p
        for edge in reversed(edges)
        for p in zip(edge["points"][::2], edge["points"][1::2])
    ]
    length = sum(math.dist(a, b) for a, b in pairwise(points))
    (args.out / "camera_tour.json").write_text(
        json.dumps({"points": points, "length_m": length, "source": str(args.network)})
    )
    LOG.info(
        "%s wierszy, %s trajektorii; droga kamery %.0f m",
        len(rows),
        meta["tracks"],
        length,
    )


if __name__ == "__main__":
    main()
