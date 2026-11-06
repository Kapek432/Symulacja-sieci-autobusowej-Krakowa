"""Przestrzenny zakres audytu dojść na podstawie rozkładów."""

import argparse
import json
import math
from pathlib import Path

import numpy as np
import yaml

from krakbus.journeys.inputs import query_departure
from krakbus.journeys.models import Limits


def analyze(offer, points, start, end, step, limits):
    """Zwraca nadzbiór słupków wsiadania i wysiadania dla danej relacji."""
    ids = sorted({s["stop_id"] for trip in offer["trips"] for s in trip["stops"]})
    index = {sid: i for i, sid in enumerate(ids)}
    coords = np.radians(
        [(offer["stops"][sid]["lat"], offer["stops"][sid]["lon"]) for sid in ids]
    )

    def distance(origin):
        delta = (coords - origin) / 2
        h = (
            np.sin(delta[:, 0]) ** 2
            + np.cos(origin[0]) * np.cos(coords[:, 0]) * np.sin(delta[:, 1]) ** 2
        )
        # Cięciwa z zachowawczym promieniem jest dolnym ograniczeniem marszu.
        return 2 * 6_330_000 * np.sqrt(h)

    neighbors = [np.flatnonzero(distance(p) <= limits.transfer_limit_m) for p in coords]
    dest = np.concatenate(neighbors)
    source = np.repeat(np.arange(len(ids)), list(map(len, neighbors)))
    trips = offer["trips"]
    width = max(len(t["stops"]) for t in trips)
    shape = (len(trips), width)
    stops = np.zeros(shape, dtype=np.int32)
    arr = np.full(shape, np.inf)
    dep = np.full(shape, -np.inf)
    pickup = np.zeros(shape, dtype=bool)
    dropoff = pickup.copy()
    for row, trip in enumerate(trips):
        for col, s in enumerate(trip["stops"]):
            stops[row, col] = index[s["stop_id"]]
            arr[row, col] = s["arrival_s"]
            dep[row, col] = s["departure_s"]
            pickup[row, col] = s["pickup"]
            dropoff[row, col] = s["dropoff"]

    def before(mask):
        return np.logical_or.accumulate(mask, axis=1)[:, :-1]

    def after(mask):
        return np.logical_or.accumulate(mask[:, ::-1], axis=1)[:, ::-1][:, 1:]

    def walk(values, reducer, empty):
        result = np.full(len(ids), empty)
        reducer.at(result, dest, values[source])
        return result

    found = {}
    for origin in ("studio", "przybyszewskiego", "plac"):
        for a, b in [(origin, "arena"), ("arena", origin)]:
            access = distance(np.radians(points[a]))
            egress = distance(np.radians(points[b]))
            relevant = set()
            # Grupujemy po sześć kolejnych startów, zachowując granice siatki.
            for first in range(start, end, 6 * step):
                last = min(first + 5 * step, end - step) + limits.horizon_s
                early = np.where(access <= limits.access_limit_m, first, np.inf)
                late = np.where(egress <= limits.egress_limit_m, last, -np.inf)
                forward, backward = [], []
                for _ in range(limits.max_transfers + 1):
                    board = pickup & (early[stops] <= dep) & (dep <= last)
                    alight = dropoff & (late[stops] >= arr) & (arr >= first)
                    forward.append(board)
                    backward.append(alight)
                    reached = dropoff[:, 1:] & before(board) & (arr[:, 1:] <= last)
                    reached_from_end = (
                        pickup[:, :-1] & after(alight) & (dep[:, :-1] >= first)
                    )
                    earliest = np.full(len(ids), np.inf)
                    latest = np.full(len(ids), -np.inf)
                    np.minimum.at(earliest, stops[:, 1:][reached], arr[:, 1:][reached])
                    np.maximum.at(
                        latest,
                        stops[:, :-1][reached_from_end],
                        dep[:, :-1][reached_from_end],
                    )
                    early = walk(earliest, np.minimum, np.inf)
                    late = np.maximum(late, walk(latest, np.maximum, -np.inf))
                for used, board in enumerate(forward):
                    alight = backward[limits.max_transfers - used]
                    relevant.update(
                        stops[:, :-1][board[:, :-1] & after(alight)].tolist()
                    )
                    relevant.update(
                        stops[:, 1:][alight[:, 1:] & before(board)].tolist()
                    )
            found[f"{a}-{b}"] = sorted(ids[i] for i in relevant)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepared = args.prepared
    cfg = yaml.safe_load(Path("configs/config.yaml").read_text())["journeys"]
    limits = Limits(**cfg["limits"])
    result = {}
    for day in cfg["expected_days"]:
        for variant in ("baseline", "new_line", "strengthening"):
            path = prepared / f"{day}-{variant}.json"
            offer = json.loads(path.read_text())
            points = {
                "studio": (50.0681446, 19.9079321),
                "arena": (50.0676764, 19.9902808),
            }
            for point, sid in [("przybyszewskiego", "A:7423"), ("plac", "A:7426")]:
                s = offer["stops"][sid]
                points[point] = (s["lat"], s["lon"])
            start, end = (int(query_departure(day, t)) for t in cfg["window_s"])
            relations = analyze(offer, points, start, end, cfg["step_s"], limits)
            union = set().union(*map(set, relations.values()))
            # Bufor obejmuje możliwy przebieg odcinka pieszego poza granicą wycinka.
            pad_lat = math.degrees(1000 / 6_330_000)
            pad_lon = pad_lat / math.cos(math.radians(51))
            locations = {sid: offer["stops"][sid] for sid in sorted(union)}
            outside = [
                sid
                for sid, s in locations.items()
                if not (
                    50.045 + pad_lat <= s["lat"] <= 50.095 - pad_lat
                    and 19.885 + pad_lon <= s["lon"] <= 20.005 - pad_lon
                )
            ]
            bounds = [
                min(s["lat"] for s in locations.values()) - pad_lat,
                min(s["lon"] for s in locations.values()) - pad_lon,
                max(s["lat"] for s in locations.values()) + pad_lat,
                max(s["lon"] for s in locations.values()) + pad_lon,
            ]
            result[path.stem] = {
                "relations": relations,
                "stops": locations,
                "needs_osm": outside,
                "bounds_swne": bounds,
            }
            print(path.stem, len(union), len(outside), bounds, flush=True)
    # Kafelki obejmują otoczenia słupków wymagających rozszerzenia wycinka.
    tiles = {}
    tile_size = 0.025
    for offer in result.values():
        for sid in offer["needs_osm"]:
            point = offer["stops"][sid]
            lat, lon = point["lat"], point["lon"]
            rows = range(
                math.floor((lat - pad_lat) / tile_size),
                math.floor((lat + pad_lat) / tile_size) + 1,
            )
            cols = range(
                math.floor((lon - pad_lon) / tile_size),
                math.floor((lon + pad_lon) / tile_size) + 1,
            )
            for row in rows:
                for col in cols:
                    tiles.setdefault((row, col), set()).add(sid)
    tile_list = [
        {
            "bounds_swne": [
                round(v * tile_size, 6) for v in (row, col, row + 1, col + 1)
            ],
            "stops": sorted(ids),
        }
        for (row, col), ids in sorted(
            tiles.items(), key=lambda item: (-len(item[1]), item[0])
        )
    ]
    out = args.output
    out.mkdir(exist_ok=False)
    (out / "tiles.json").write_text(json.dumps(tile_list, indent=2) + "\n")
    (out / "scope.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    )


if __name__ == "__main__":
    main()
