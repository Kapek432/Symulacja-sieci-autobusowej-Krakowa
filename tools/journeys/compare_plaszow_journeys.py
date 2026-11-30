"""Porównuje planowe podróże przez Płaszów i bliższe stacje kolejowe."""

import argparse
from collections import Counter
from pathlib import Path
from statistics import mean, median

import pandas as pd

from tools.journeys.compare_plaszow_access import (
    DAYS,
    DWORCOWA_INBOUND,
    WINDOW,
    load_day,
    longest_143_time,
    seconds,
    shuttle_schedule,
    with_detours,
)

ORIGINS = {
    "645-04": "Kabel",
    "660-01": "Prokocim Rynek",
    "664-01": "Bieżanów Szkoła",
    "713-01": "Złocieniowa",
}
SHUTTLE_STOPS = (
    "645-04",
    "659-01",
    "660-01",
    "661-01",
    "663-01",
    "664-01",
    "665-01",
    "712-01",
    "713-01",
    "715-02",
)
ROUTE_PROFILES = ((1.25, 180), (0.9, 180), (1.25, 300))
TRAIN_TRANSFER_S = 300
HORIZON_S = 7200

# Wybrane pociągi w kierunku centrum z tabeli Tarnów - Kraków na 25.10-12.12.2026.
# Kolumny podają odjazdy ze Złocienia, Bieżanowa, Prokocimia i Płaszowa oraz przyjazd do Głównego.
# Puste pole oznacza brak postoju handlowego. Daty obejmują piątek (13), sobotę (14) i niedzielę (15).
EAST_TRAINS = (
    ("34206/7", (13, 14, 15), "15:38", "15:40", "15:42", "15:45", "15:52"),
    ("33476/7", (13,), "16:24", "16:26", "16:29", "16:34", "16:41"),
    ("33478", (13, 14, 15), "16:56", "16:58", "17:01", "17:04", "17:11"),
    ("33480", (13,), "17:15", "17:17", "17:20", "17:22", "17:29"),
    ("30684", (13, 14, 15), "17:54", "17:56", "17:59", "18:04", "18:11"),
    ("30608", (13, 14, 15), "18:27", "18:29", "", "18:33", "18:40"),
    ("33482", (13, 14, 15), "19:01", "19:03", "19:06", "19:09", "19:16"),
    ("30610", (13, 14, 15), "19:22", "19:24", "19:27", "19:30", "19:37"),
    ("33484", (13, 14, 15), "20:24", "20:26", "20:29", "20:31", "20:39"),
    ("33142", (13, 14, 15), "20:40", "20:42", "", "20:46", "20:53"),
)


def rail_offers(day, platform, destination):
    """Buduje planowe możliwości odjazdu i dotarcia dla każdego miejsca wsiadania [s]."""
    plaszow = f"plaszow-{platform}"
    ska1 = range(seconds("15:26:00"), seconds("21:27:00"), 1800)
    west = {"drozdzownia": -540, "biezanow-ska1": -360, "prokocim": -180, plaszow: 0}
    arrival_offset = 420 if destination == "glowny" else 1620
    offers = {
        station: [
            (departure + offset, departure + arrival_offset) for departure in ska1
        ]
        for station, offset in west.items()
    }
    airport_from_main = [(departure + 600, departure + 1620) for departure in ska1]
    if destination == "lotnisko":
        offers["glowny"] = airport_from_main
    for _, dates, *times in EAST_TRAINS:
        if int(day[-2:]) not in dates:
            continue
        *departures, arrival = [seconds(t + ":00") if t else None for t in times]
        final = arrival
        if destination == "lotnisko":
            final = next(
                (
                    land
                    for dep, land in airport_from_main
                    if dep >= arrival + TRAIN_TRANSFER_S
                ),
                None,
            )
        if final is not None:
            for station, departure in zip(
                ("zlocien", "biezanow-ska3", "prokocim", plaszow),
                departures,
                strict=True,
            ):
                if departure is not None:
                    offers.setdefault(station, []).append((departure, final))
    return offers


def city_rides(visits, walks):
    """Zwraca planowe połączenia bez przesiadki między słupkami potrzebnymi w analizie."""
    nodes = walks.loc[walks.kind.eq("origin"), "to_node"]
    stations = walks.loc[walks.kind.eq("rail"), "from_stop"]
    start = visits.loc[
        visits.stop_code.isin(nodes) & visits.pickup_type.isin(["0", ""])
    ]
    end = visits.loc[
        visits.stop_code.isin(stations) & visits.drop_off_type.isin(["0", ""])
    ]
    pairs = start.merge(end, on=["agency", "trip_id"], suffixes=("_a", "_b"))
    pairs = pairs.loc[pairs.sequence_a < pairs.sequence_b]
    return pairs[["stop_code_a", "stop_code_b", "dep_a", "arr_b"]].rename(
        columns={
            "stop_code_a": "start",
            "stop_code_b": "end",
            "dep_a": "dep",
            "arr_b": "arr",
        }
    )


def shuttle_rides(visits, offset_s):
    """Rozpisuje dowóz także dla przystanków 143 osiągalnych z punktów startu."""
    starts, to_station, _, occupied_s = shuttle_schedule(visits)
    rows = []
    for stop in SHUTTLE_STOPS:
        to_dworcowa = longest_143_time(visits, stop, DWORCOWA_INBOUND)
        to_platform_stop = to_dworcowa + 120
        rows.extend(
            (
                stop,
                "dworzec",
                start + offset_s + to_station - to_platform_stop,
                start + offset_s + to_station,
            )
            for start in starts
        )
    return pd.DataFrame(rows, columns=["start", "end", "dep", "arr"]), occupied_s


def opportunities(rides, walks, origin, offers, destination, speed, buffer_s):
    """Zwraca trasy z najpóźniejszym początkiem, przyjazdem, marszem i stacją początkową."""
    board = (
        walks.loc[walks.kind.eq("origin") & walks.from_stop.eq(origin)]
        .set_index("to_node")
        .distance_m.to_dict()
    )
    transfers = (
        walks.loc[walks.kind.eq("rail")]
        .groupby("from_stop")[["to_node", "distance_m"]]
        .agg(list)
    )
    links = {
        stop: tuple(zip(row.to_node, row.distance_m, strict=True))
        for stop, row in transfers.iterrows()
    }
    paths = []
    for station, distance in links.get(origin, ()):
        for dep, arrival in offers.get(station, ()):
            paths.append(
                (dep - distance / speed - buffer_s, arrival, distance, station)
            )
    for ride in rides.loc[rides.start.isin(board)].itertuples():
        access_m = board[ride.start]
        latest = ride.dep - access_m / speed
        for station, distance in links.get(ride.end, ()):
            reached = ride.arr + distance / speed
            walk_m = access_m + distance
            if station == destination:
                paths.append((latest, reached, walk_m, "komunikacja miejska"))
            required = TRAIN_TRANSFER_S if station == "glowny" else buffer_s
            for dep, arrival in offers.get(station, ()):
                if dep >= reached + required:
                    paths.append((latest, arrival, walk_m, station))
    return paths


def evaluate(paths):
    """Wybiera najwcześniejsze przyjazdy na wspólnej siatce, z rozstrzygnięciem po marszu."""
    # Przegląd od najpóźniejszego startu pozwala dopisywać połączenia do zbioru
    # opcji osiągalnych bez ponownego przeglądania wszystkich przejazdów.
    ordered = sorted(paths, reverse=True)
    cursor, best = 0, (float("inf"), 0, "")
    for start in reversed(WINDOW):
        while cursor < len(ordered) and ordered[cursor][0] >= start:
            _, arrival, walk_m, station = ordered[cursor]
            best = min(best, (arrival, walk_m, station))
            cursor += 1
        yield best if best[0] <= start + HORIZON_S else None


def compare(visits, walks, day):
    """Liczy pary wyników na przyjazd do celu i podaje związany z nimi nakład taboru."""
    base_rides = city_rides(visits, walks)
    changed, _, detours = with_detours(visits, 240)
    # Wariant główny zgrywamy z SKA1 o :26 do centrum, wcześniejsze :45
    # zachowujemy jako porównanie minut odjazdu przy tym samym nakładzie.
    separate, occupied_s = shuttle_rides(visits, 600)
    earlier, _ = shuttle_rides(visits, 0)
    variants = (
        ("podjazd143", city_rides(changed, walks), detours * 4, 0),
        ("dowoz-z-kokotowa", pd.concat([base_rides, separate]), 0, occupied_s / 3600),
        ("dowoz-minuta45", pd.concat([base_rides, earlier]), 0, occupied_s / 3600),
    )
    for speed, buffer_s in ROUTE_PROFILES:
        for platform in (2, 3):
            for destination in ("glowny", "lotnisko"):
                offers = rail_offers(day, platform, destination)
                for origin, description in ORIGINS.items():
                    base = tuple(
                        evaluate(
                            opportunities(
                                base_rides,
                                walks,
                                origin,
                                offers,
                                destination,
                                speed,
                                buffer_s,
                            )
                        )
                    )
                    for name, rides, detour_min, shuttle_hours in variants:
                        other = tuple(
                            evaluate(
                                opportunities(
                                    rides,
                                    walks,
                                    origin,
                                    offers,
                                    destination,
                                    speed,
                                    buffer_s,
                                )
                            )
                        )
                        pairs = list(zip(base, other, strict=True))
                        comparable = [
                            (a, b) for a, b in pairs if a is not None and b is not None
                        ]
                        gains = [a[0] - b[0] for a, b in comparable]
                        walk_gains = [a[1] - b[1] for a, b in comparable]
                        base_stations = Counter(a[2] for a, _ in comparable)
                        variant_stations = Counter(b[2] for _, b in comparable)
                        yield {
                            "day": day,
                            "origin": description,
                            "destination": destination,
                            "scenario": name,
                            "speed_m_s": speed,
                            "buffer_s": buffer_s,
                            "platform": platform,
                            "queries": len(pairs),
                            "paired": len(comparable),
                            "base_only": sum(
                                a is not None and b is None for a, b in pairs
                            ),
                            "variant_only": sum(
                                a is None and b is not None for a, b in pairs
                            ),
                            "faster_1min": sum(gain >= 60 for gain in gains),
                            "slower_1min": sum(gain <= -60 for gain in gains),
                            "gained_mean_s": mean(gains) if gains else None,
                            "gained_median_s": median(gains) if gains else None,
                            "gained_max_s": max(gains, default=None),
                            "mean_walk_saved_m": mean(walk_gains)
                            if walk_gains
                            else None,
                            "shorter_walk_100m": sum(
                                gain >= 100 for gain in walk_gains
                            ),
                            "base_boarding": dict(sorted(base_stations.items())),
                            "variant_boarding": dict(sorted(variant_stations.items())),
                            "detour_running_min": detour_min,
                            "shuttle_vehicle_hours": shuttle_hours,
                        }


def main():
    """Odtwarza porównanie z historycznych GTFS i jawnej tabeli oszacowań dojścia."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--bus", required=True, type=Path)
    parser.add_argument(
        "--walks", type=Path, default=Path("configs/scenarios/plaszow-walks.csv")
    )
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    walks = pd.read_csv(args.walks)
    rows = []
    for day in DAYS:
        stamp = "12" if day == "20261113" else "14"
        files = (
            (args.bus, "MPK"),
            (args.inputs / f"gtfs-mobilis-202611{stamp}.zip", "Mobilis"),
            (args.inputs / "gtfs-tram-20261113.zip", "tramwaj"),
        )
        visits = pd.concat(
            [load_day(path, day, name) for path, name in files], ignore_index=True
        )
        rows.extend(compare(visits, walks, day))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).to_csv(args.output, index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
