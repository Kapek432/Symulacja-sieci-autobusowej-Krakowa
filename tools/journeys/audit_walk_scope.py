"""Przestrzenny zakres audytu dojść na podstawie rozkładów."""

import argparse
import json
import math
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

from krakbus.journeys.inputs import file_sha, query_departure
from krakbus.journeys.models import Limits


def analyze(offer, points, start, end, step, limits, arrival_bounds=None, group_size=6):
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

    neighbors, walk_distances = [], []
    for point in coords:
        values = distance(point)
        indices = np.flatnonzero(values <= limits.transfer_limit_m)
        neighbors.append(indices)
        if arrival_bounds is not None:
            walk_distances.append(values[indices])
    dest = np.concatenate(neighbors)
    source = np.repeat(np.arange(len(ids)), list(map(len, neighbors)))
    walk_s = 0
    if arrival_bounds is not None:
        # Zapas na niedokładne punkty słupków. Przesiew zachowuje ścieżki,
        # które mogłyby skrócić próbną podróż, bez uznawania ich za wykonalne.
        transfer_m = np.concatenate(walk_distances)
        walk_s = np.maximum(0, transfer_m - 30) / limits.walking_speed_m_s
        walk_s += limits.transfer_buffer_s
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
        adjustment = walk_s if reducer is np.minimum else -walk_s
        reducer.at(result, dest, values[source] + adjustment)
        return result

    found = {}
    for origin in ("studio", "przybyszewskiego", "plac"):
        for a, b in [(origin, "arena"), ("arena", origin)]:
            access = distance(np.radians(points[a]))
            egress = distance(np.radians(points[b]))
            relevant = set()
            # Grupujemy kolejne starty, zachowując granice siatki.
            for first in range(start, end, group_size * step):
                last = (
                    min(first + (group_size - 1) * step, end - step) + limits.horizon_s
                )
                if arrival_bounds is not None:
                    last = min(last, arrival_bounds.get((a, b, first), last))
                early = np.where(access <= limits.access_limit_m, first, np.inf)
                late = np.where(egress <= limits.egress_limit_m, last, -np.inf)
                if arrival_bounds is not None:
                    early += (
                        np.maximum(0, access - 150) / limits.walking_speed_m_s
                        + limits.initial_buffer_s
                    )
                    late -= np.maximum(0, egress - 150) / limits.walking_speed_m_s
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


def grid_arrival_bounds(grid, day, variant, start, end, step, group_size):
    """Wyznacz najpóźniejsze przyjazdy w grupach próbnej siatki."""
    rows = grid["rows"]
    if grid["day"] != day or len(rows) != 6 * len(range(start, end, step)):
        raise ValueError("Niezgodny rozmiar lub dzień próbnej siatki")
    arrivals, seen, incomplete = {}, set(), set()
    for row in rows:
        clock = int(row["journey"]["departure_s"])
        relation = row["relation"].replace("plac_inwalidow", "plac")
        a, b = (
            ("arena", relation)
            if row["origin"] == "osm:3653156391"
            else (relation, "arena")
        )
        key = a, b, clock
        if (
            relation not in {"studio", "przybyszewskiego", "plac"}
            or row["variant"] != variant
            or key in seen
            or clock not in range(start, end, step)
        ):
            raise ValueError("Niespójny wiersz próbnej siatki")
        seen.add(key)
        group = a, b, start + (clock - start) // (group_size * step) * group_size * step
        arrival = row["journey"]["arrival_s"]
        if arrival is None:
            incomplete.add(group)
        else:
            arrivals[group] = max(arrivals.get(group, 0), arrival)
    return {key: value for key, value in arrivals.items() if key not in incomplete}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--bound-by-grid", type=Path)
    parser.add_argument("--group-size", type=int, default=6)
    args = parser.parse_args()
    if not 1 <= args.group_size <= 6:
        parser.error("Rozmiar grupy musi należeć do zakresu 1–6")
    prepared = args.prepared
    cfg = yaml.safe_load(Path("configs/config.yaml").read_text())["journeys"]
    limits = Limits(**cfg["limits"])
    result = {}
    if args.bound_by_grid:
        # Dłuższy zasięg kompensuje przybliżenie współrzędnych i szacunek
        # czasu Studio. Wynik jest listą do kontroli, a nie certyfikatem.
        limits = replace(
            limits,
            access_limit_m=limits.access_limit_m + 150,
            egress_limit_m=limits.egress_limit_m + 150,
            transfer_limit_m=limits.transfer_limit_m + 30,
        )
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
            bounds_by_grid = None
            if args.bound_by_grid:
                grid_path = args.bound_by_grid / f"grid-{day}-{variant}.json"
                grid = json.loads(grid_path.read_text())
                if grid["offer_sha256"][variant] != file_sha(path):
                    raise ValueError("Siatka pochodzi z innej oferty")
                bounds_by_grid = grid_arrival_bounds(
                    grid, day, variant, start, end, cfg["step_s"], args.group_size
                )
                points["arena"] = (50.067687, 19.9905823)
            relations = analyze(
                offer,
                points,
                start,
                end,
                cfg["step_s"],
                limits,
                bounds_by_grid,
                args.group_size,
            )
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
            if args.bound_by_grid:
                result[path.stem]["trial_grid_sha256"] = file_sha(grid_path)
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
