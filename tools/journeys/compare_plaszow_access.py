"""Porównanie planowego dojścia do SKA1 z Kabla przy podjazdach linii 143."""

import argparse
from bisect import bisect_left
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

import pandas as pd

from krakbus.ingest.gtfs_versions import active_services

DAYS = ("20261113", "20261114", "20261115")
WINDOW = range(15 * 3600, 19 * 3600, 60)
DWORCOWA_INBOUND = "644-04"
# Punkt wyjścia to słupek Kabel 04. Pozostałe początki to osiągalne
# słupki na Kablu. Długości dojść po OSM, w metrach.
ACCESS = {"645-04": 0, "645-03": 169, "645-01": 77, "645-02": 134}
WALKS = {
    "644-04": (503, 521),
    "644-05": (510, 528),
    "644-01": (471, 489),
    "644-02": (465, 483),
    "470-01": (226, 243),
    "470-02": (163, 153),
    "dworzec": (192, 210),
    "645-04": (1022, 1039),
}
# Popołudniowe kursy codzienne z tabeli SKA1 obowiązującej 25.10-12.12.2026.
TRAINS = {
    "Wieliczka": tuple(range(15 * 3600 + 15 * 60, 20 * 3600 + 16 * 60, 1800)),
    "Lotnisko": tuple(range(15 * 3600 + 26 * 60, 20 * 3600 + 27 * 60, 1800)),
}
WALK_SPEED_M_S = 1.25
MIN_TURN_S = 360


def seconds(value):
    """Zamienia godzinę GTFS, także po północy, na sekundy doby obsługi."""
    hours, minutes, seconds = map(int, value.split(":"))
    return hours * 3600 + minutes * 60 + seconds


def load_day(path, day, agency):
    """Wczytuje wizyty, identyfikatory obiegów i zgody na wsiadanie lub wysiadanie."""
    with ZipFile(path) as feed:

        def read(name):
            return pd.read_csv(
                feed.open(f"{name}.txt"), dtype=str, keep_default_na=False
            )

        calendar = active_services(read("calendar"), read("calendar_dates"))
        active = calendar.loc[calendar.date == day, "service_id"]
        trips = read("trips").loc[lambda frame: frame.service_id.isin(active)]
        trips = trips.merge(
            read("routes")[["route_id", "route_short_name"]], on="route_id"
        )
        visits = read("stop_times").merge(trips, on="trip_id")
        visits = visits.merge(read("stops")[["stop_id", "stop_code"]], on="stop_id")
    visits["sequence"] = visits.stop_sequence.astype(int)
    visits["arr"] = visits.arrival_time.map(seconds)
    visits["dep"] = visits.departure_time.map(seconds)
    visits["agency"] = agency
    return visits.sort_values(["trip_id", "sequence"])


def with_detours(visits, extra_s):
    """Dodaje podjazd po Dworcowej, gdy zmieści się przed następnym kursem w obiegu."""
    ends = (
        visits.groupby(["agency", "trip_id"], as_index=False)
        .agg(
            block_id=("block_id", "first"),
            start=("dep", "first"),
            end=("arr", "last"),
            first_stop=("stop_id", "first"),
            last_stop=("stop_id", "last"),
        )
        .sort_values("start")
    )
    ends[["next_start", "next_stop"]] = ends.groupby(["agency", "block_id"])[
        ["start", "first_stop"]
    ].shift(-1)
    slack = ends.set_index(["agency", "trip_id"])
    candidates = visits.loc[
        (visits.agency == "Mobilis")
        & (visits.route_short_name == "143")
        & visits.stop_code.eq(DWORCOWA_INBOUND)
        & visits.dep.between(WINDOW.start, WINDOW.stop - 1)
    ]
    changed = visits.copy()
    new_stops = []
    for stop in candidates.itertuples():
        run = slack.loc[(stop.agency, stop.trip_id)]
        # Kurs bez następcy też zostaje poza wariantem, by zachować koniec pracy.
        if (
            not run.block_id
            or pd.isna(run.next_start)
            or run.last_stop != run.next_stop
            or run.next_start - run.end < MIN_TURN_S + extra_s
        ):
            continue
        later = (
            (changed.agency == stop.agency)
            & (changed.trip_id == stop.trip_id)
            & (changed.sequence > stop.sequence)
        )
        changed.loc[later, ["arr", "dep"]] += extra_s
        new_stops.append(
            {
                "agency": stop.agency,
                "trip_id": stop.trip_id,
                "route_short_name": stop.route_short_name,
                "stop_code": "dworzec",
                "sequence": stop.sequence + 0.5,
                "arr": stop.dep + extra_s // 2,
                "drop_off_type": "0",
            }
        )
    if new_stops:
        changed = pd.concat([changed, pd.DataFrame(new_stops)], ignore_index=True)
    return changed, len(candidates), len(new_stops)


def connections(visits):
    """Zwraca kursy bez przesiadki od słupków na Kablu do przystanków przy stacji."""
    start = visits.loc[
        visits.stop_code.isin(ACCESS) & visits.pickup_type.isin(["0", ""])
    ]
    finish = visits.loc[
        visits.stop_code.isin(WALKS.keys() - {"645-04"})
        & visits.drop_off_type.isin(["0", ""])
    ]
    pairs = start.merge(finish, on=["agency", "trip_id"], suffixes=("_start", "_end"))
    pairs = pairs.loc[pairs.sequence_start < pairs.sequence_end]
    return [
        (
            row.dep_start - ACCESS[row.stop_code_start] / WALK_SPEED_M_S,
            row.arr_end,
            row.stop_code_end,
        )
        for row in pairs.itertuples()
    ]


def evaluate(visits, platform, buffer_s, trains):
    """Dla wspólnych minut startu zwraca planowy czas od Kabla do peronu i odjazd SKA1."""
    return_times = []
    for start in WINDOW:
        arrival = min(
            start + WALKS["645-04"][platform] / WALK_SPEED_M_S,
            min(
                (
                    arr + WALKS[stop][platform] / WALK_SPEED_M_S
                    for latest_start, arr, stop in visits
                    if latest_start >= start
                ),
                default=float("inf"),
            ),
        )
        train_index = bisect_left(trains, arrival + buffer_s)
        return_times.append((arrival - start, trains[train_index]))
    return return_times


def longest_143_time(visits, start, end):
    """Zwraca najdłuższy planowy czas między słupkami 143 w oknie 14:00-20:00 [s]."""
    route = visits.loc[visits.agency.eq("Mobilis") & visits.route_short_name.eq("143")]
    pairs = route.loc[route.stop_code.eq(start)].merge(
        route.loc[route.stop_code.eq(end)], on="trip_id", suffixes=("_a", "_b")
    )
    pairs = pairs.loc[
        (pairs.sequence_a < pairs.sequence_b)
        & pairs.dep_a.between(14 * 3600, 20 * 3600)
    ]
    if pairs.empty:
        raise ValueError(f"Brak danych o jeździe między {start} a {end}")
    return int((pairs.arr_b - pairs.dep_a).max())


def shuttle_schedule(visits):
    """Układa cztery godzinne cykle i zwraca odjazdy, czasy jazdy oraz zajętość [s]."""
    # Po 2 min na dowiązanie do pętli względem rozkładowego punktu na Wielickiej.
    to_station = longest_143_time(visits, "715-02", DWORCOWA_INBOUND) + 120
    to_kokotow = 120 + longest_143_time(visits, "644-05", "715-02")
    if to_station + to_kokotow + 2 * MIN_TURN_S > 3600:
        raise ValueError("Godzinny cykl nie mieści się przy jednym autobusie")
    # Odjazd z Kokotowa o :45 pozwala dojechać z zapasem na SKA1 o :15.
    starts = range(14 * 3600 + 45 * 60, 18 * 3600 + 45 * 60, 3600)
    occupied_s = starts[-1] - starts[0] + to_station + MIN_TURN_S + to_kokotow
    return starts, to_station, to_kokotow, occupied_s


def shuttle(visits):
    """Zwraca odjazdy spod słupka Kabel 04 i czas zajęcia osobnego autobusu [s]."""
    starts, to_station, _, occupied_s = shuttle_schedule(visits)
    from_kabel = longest_143_time(visits, "645-04", DWORCOWA_INBOUND) + 120
    arrivals = [
        (start + to_station - from_kabel, start + to_station, "dworzec")
        for start in starts
    ]
    return arrivals, occupied_s


def compare(day, visits):
    """Porównuje bazę i wykonalne czasowo podjazdy dla jawnych założeń wrażliwości."""
    base_connections = connections(visits)
    scenarios = []
    for extra_s in (180, 240, 300):
        changed, available, modified = with_detours(visits, extra_s)
        scenarios.append(
            (
                "podjazd143",
                connections(changed),
                extra_s,
                available,
                modified,
                modified * extra_s,
                0,
            )
        )
    local_shuttle, occupied_s = shuttle(visits)
    scenarios.append(
        ("dowoz-z-kokotowa", base_connections + local_shuttle, 0, 0, 0, 0, occupied_s)
    )
    for (
        name,
        departures,
        extra_s,
        available,
        modified,
        added_running_s,
        occupied_s,
    ) in scenarios:
        for platform in range(2):
            for buffer_s in (60, 180, 300):
                for direction, trains in TRAINS.items():
                    base = evaluate(base_connections, platform, buffer_s, trains)
                    offer = evaluate(departures, platform, buffer_s, trains)
                    reach_delta = [
                        a[0] - b[0] for a, b in zip(base, offer, strict=True)
                    ]
                    train_delta = [
                        a[1] - b[1] for a, b in zip(base, offer, strict=True)
                    ]
                    yield {
                        "service_date": day,
                        "scenario": name,
                        "detour_s": extra_s,
                        "platform": platform + 2,
                        "buffer_s": buffer_s,
                        "rail_direction": direction,
                        "queries": len(base),
                        "eligible_window": available,
                        "detours": modified,
                        "detour_running_minutes": added_running_s / 60,
                        "shuttle_vehicle_hours": occupied_s / 3600,
                        "mean_access_gain_s": mean(reach_delta),
                        "mean_rail_gain_s": mean(train_delta),
                        "earlier_train": sum(change > 0 for change in train_delta),
                        "later_train": sum(change < 0 for change in train_delta),
                    }


def main():
    """Odtwarza pilotaż i zapisuje oddzielne wyniki dla dni, kierunków i peronów."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", required=True, type=Path)
    parser.add_argument("--bus", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = []
    for day in DAYS:
        mobilis_stamp = "12" if day == "20261113" else "14"
        feeds = [
            (args.bus, "MPK"),
            (args.inputs / f"gtfs-mobilis-202611{mobilis_stamp}.zip", "Mobilis"),
            (args.inputs / "gtfs-tram-20261113.zip", "tramwaj"),
        ]
        visits = pd.concat(
            [load_day(path, day, name) for path, name in feeds], ignore_index=True
        )
        # Do obliczeń potrzebne są kursy z obu końców analizy oraz całe obiegi Mobilisu.
        needed = visits.loc[
            visits.stop_code.isin(ACCESS.keys() | WALKS.keys()), ["agency", "trip_id"]
        ]
        local = visits.merge(needed.drop_duplicates(), on=["agency", "trip_id"])
        mobilis = visits.loc[visits.agency == "Mobilis"]
        local = pd.concat(
            [local.loc[local.agency != "Mobilis"], mobilis], ignore_index=True
        )
        result.extend(compare(day, local))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(result).to_csv(args.output, index=False, float_format="%.6f")


if __name__ == "__main__":
    main()
