"""Ścisły odczyt jednej jawnie wybranej historycznej wersji GTFS."""

import hashlib
import io
import math
import re
import zipfile
from datetime import UTC, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd

from krakbus.ingest.gtfs_versions import active_services
from krakbus.journeys.models import Stop, StopTime, Timetable, TransferRule, Trip


def _clock(value: str) -> int:
    if not re.fullmatch(r"\d{2,}:\d{2}:\d{2}", value):
        raise ValueError(f"Niepoprawny czas GTFS: {value!r}")
    h, m, s = map(int, value.split(":"))
    if m > 59 or s > 59:
        raise ValueError(f"Niepoprawny czas GTFS: {value!r}")
    return h * 3600 + m * 60 + s


def _unique(frame: pd.DataFrame, key: str) -> None:
    if frame[key].eq("").any() or frame[key].duplicated().any():
        raise ValueError(f"Pusty lub powtórzony klucz {key}")


def load_feed(
    path: Path,
    namespace: str,
    start: datetime,
    end: datetime,
    *,
    allow_driver_request: bool = False,
) -> Timetable:
    """Wczytuje aktywne kursy przecinające jawny horyzont UTC.

    Args:
        path: Archiwum jednej historycznej wersji; nie jest aktualizowane ani pobierane.
        namespace: Niepusty prefiks A/M/T bez dwukropka, oddzielający identyfikatory.
        start: Świadomy strefy początek horyzontu, włącznie.
        end: Świadomy strefy koniec horyzontu, włącznie.
        allow_driver_request: Jawne założenie, że pasażer może uzgodnić obsługę
            z kierowcą (typ 3) bez dodatkowego czasu; telefoniczne rezerwacje
            typu 2 nadal wymagają osobnego kontraktu i są odrzucane.

    Returns:
        Rozkład z pełnymi kursami i wszystkimi słupkami źródła. Czasy są sekundami
        epoki UTC. Dwie realizacje tego samego trip_id rozróżnia service_date.

    Raises:
        ValueError: Niepoprawne dane, strefa, horyzont, klucze, chronologia lub
            nieobsługiwane kursy na żądanie, częstotliwości albo przesiadki w pojeździe.
    """
    if not re.fullmatch(r"[A-Za-z0-9_-]+", namespace):
        raise ValueError("Niepoprawna przestrzeń nazw")
    if start.utcoffset() is None or end.utcoffset() is None or end <= start:
        raise ValueError("Horyzont wymaga świadomych strefy i uporządkowanych dat")
    prefix = lambda value: f"{namespace}:{value}"
    raw = Path(path).read_bytes()
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        if len(set(archive.namelist())) != len(archive.namelist()):
            raise ValueError("Powtórzona nazwa tabeli w archiwum")

        def read(name, columns=(), optional=False):
            if name not in archive.namelist():
                if optional:
                    return None
                raise ValueError(f"Brak tabeli {name}")
            frame = pd.read_csv(archive.open(name), dtype=str, keep_default_na=False)
            if not set(columns) <= set(frame.columns):
                raise ValueError(
                    f"Brak kolumn w {name}: {set(columns) - set(frame.columns)}"
                )
            return frame

        agency = read("agency.txt", ["agency_timezone"])
        if set(agency.agency_timezone) != {"Europe/Warsaw"}:
            raise ValueError("Wymagana jawna strefa Europe/Warsaw")
        routes = read("routes.txt", ["route_id", "route_type"])
        trips = read("trips.txt", ["trip_id", "route_id", "service_id"])
        stops = read("stops.txt", ["stop_id", "stop_name", "stop_lat", "stop_lon"])
        times = read(
            "stop_times.txt",
            ["trip_id", "stop_id", "stop_sequence", "arrival_time", "departure_time"],
        )
        cal = read("calendar.txt", optional=True)
        dates = read("calendar_dates.txt", optional=True)
        transfers = read(
            "transfers.txt",
            ["from_stop_id", "to_stop_id", "transfer_type"],
            optional=True,
        )
        frequencies = read("frequencies.txt", optional=True)
    if frequencies is not None and len(frequencies):
        raise ValueError("Częstotliwości wymagają jawnej ekspansji przed importem")
    for frame, key in [(routes, "route_id"), (trips, "trip_id"), (stops, "stop_id")]:
        _unique(frame, key)
    if not set(routes.route_type) <= {"0", "3", "900"}:
        raise ValueError("Nieobsługiwany typ transportu")
    if (
        not set(trips.route_id) <= set(routes.route_id)
        or not set(times.trip_id) <= set(trips.trip_id)
        or not set(times.stop_id) <= set(stops.stop_id)
    ):
        raise ValueError("Nieznany klucz kursu, linii lub słupka")
    try:
        times["sequence"] = pd.to_numeric(times.stop_sequence, errors="raise")
        if (
            (times.sequence < 0).any()
            or (times.sequence % 1 != 0).any()
            or times.duplicated(["trip_id", "sequence"]).any()
        ):
            raise ValueError("Niepoprawna kolejność słupków")
        times["arr"] = times.arrival_time.map(_clock)
        times["dep"] = times.departure_time.map(_clock)
    except (TypeError, KeyError) as error:
        raise ValueError("Niepoprawne czasy przystankowe") from error
    for column in ["pickup_type", "drop_off_type"]:
        if column not in times:
            times[column] = "0"
        times[column] = times[column].replace("", "0")
        if not set(times[column]) <= (
            {"0", "1", "3"} if allow_driver_request else {"0", "1"}
        ):
            raise ValueError("Obsługa na żądanie wymaga osobnego kontraktu")
    by_trip = {}
    for tid, group in times.sort_values("sequence").groupby("trip_id"):
        if (
            len(group) < 2
            or (group.dep < group.arr).any()
            or any(b < a for a, b in zip(group.dep.iloc[:-1], group.arr.iloc[1:]))
        ):
            raise ValueError(f"Niepoprawna chronologia kursu {tid}")
        by_trip[tid] = tuple(group.itertuples(index=False))
    if set(trips.trip_id) - set(by_trip):
        raise ValueError("Kurs bez pełnej listy obsług")
    if cal is None and dates is None:
        raise ValueError("Brak kalendarza usług")
    known_services = set()
    weekdays = [
        "monday",
        "tuesday",
        "wednesday",
        "thursday",
        "friday",
        "saturday",
        "sunday",
    ]
    for frame, columns in [
        (cal, ["service_id", "start_date", "end_date", *weekdays]),
        (dates, ["service_id", "date", "exception_type"]),
    ]:
        if frame is None:
            continue
        if not set(columns) <= set(frame.columns) or frame.service_id.eq("").any():
            raise ValueError("Niepoprawny schemat kalendarza")
        known_services.update(frame.service_id)
        for column in [c for c in columns if c.endswith("date")]:
            for value in frame[column]:
                if not re.fullmatch(r"\d{8}", value):
                    raise ValueError("Niepoprawna data kalendarza")
                datetime.strptime(value, "%Y%m%d")
    if cal is not None:
        _unique(cal, "service_id")
        if (cal.start_date > cal.end_date).any() or any(
            not set(cal[c]) <= {"0", "1"} for c in weekdays
        ):
            raise ValueError("Niepoprawny zakres lub dni tygodnia kalendarza")
    if dates is not None and (
        not set(dates.exception_type) <= {"1", "2"}
        or dates.duplicated(["service_id", "date"]).any()
    ):
        raise ValueError("Niepoprawne wyjątki kalendarza")
    if not set(trips.service_id) <= known_services:
        raise ValueError("Nieznana usługa kalendarza kursu")
    calendar = active_services(cal, dates)
    result_stops = {}
    for row in stops.itertuples(index=False):
        lat, lon = float(row.stop_lat), float(row.stop_lon)
        if (
            not math.isfinite(lat)
            or not math.isfinite(lon)
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
        ):
            raise ValueError("Niepoprawne współrzędne słupka")
        sid = prefix(row.stop_id)
        result_stops[sid] = Stop(
            sid,
            row.stop_name,
            lat,
            lon,
            getattr(row, "stop_code", ""),
            prefix(row.parent_station) if getattr(row, "parent_station", "") else "",
        )
    for stop in result_stops.values():
        seen = set()
        node = stop.stop_id
        while node:
            if node in seen or node not in result_stops:
                raise ValueError("Błędna hierarchia słupków")
            seen.add(node)
            node = result_stops[node].parent_station
    records = []
    trip_data = trips.set_index("trip_id")
    # Kalendarz obejmuje także wcześniejsze daty z godzinami ponad 24:00.
    max_clock = int(times.dep.max()) if len(times) else 0
    for service_day, active in calendar.groupby("date"):
        day = datetime.strptime(service_day, "%Y%m%d").date()
        # Definicja GTFS: lokalne południe minus 12 h czasu rzeczywistego,
        # co rozstrzyga przejście czasu letniego bez niejednoznacznej północy.
        epoch = (
            datetime.combine(day, time(12), ZoneInfo("Europe/Warsaw"))
            .astimezone(UTC)
            .timestamp()
            - 43200
        )
        if epoch + max_clock < start.timestamp() or epoch > end.timestamp():
            continue
        for tid in trips.loc[trips.service_id.isin(set(active.service_id)), "trip_id"]:
            rows = by_trip[tid]
            if (
                epoch + rows[-1].arr < start.timestamp()
                or epoch + rows[0].dep > end.timestamp()
            ):
                continue
            visits = tuple(
                StopTime(
                    prefix(v.stop_id),
                    epoch + v.arr,
                    epoch + v.dep,
                    v.pickup_type in ({"0", "3"} if allow_driver_request else {"0"}),
                    v.drop_off_type in ({"0", "3"} if allow_driver_request else {"0"}),
                )
                for v in rows
            )
            records.append(
                Trip(prefix(tid), prefix(trip_data.loc[tid, "route_id"]), day, visits)
            )
    rules = []
    if transfers is not None:
        for row in transfers.to_dict("records"):
            if row["from_stop_id"] not in set(stops.stop_id) or row[
                "to_stop_id"
            ] not in set(stops.stop_id):
                raise ValueError("Nieznany słupek przesiadki")
            kind = int(row["transfer_type"] or 0)
            if kind == 2 and not row.get("min_transfer_time"):
                raise ValueError("Brak wymaganego minimum przesiadki")
            minimum = float(row.get("min_transfer_time") or 0)
            if kind not in [0, 1, 2, 3] or not math.isfinite(minimum) or minimum < 0:
                raise ValueError("Nieobsługiwana reguła przesiadki")
            conditions = []
            for key, known in [
                ("from_trip_id", set(trips.trip_id)),
                ("to_trip_id", set(trips.trip_id)),
                ("from_route_id", set(routes.route_id)),
                ("to_route_id", set(routes.route_id)),
            ]:
                value = row.get(key, "")
                if value and value not in known:
                    raise ValueError(f"Nieznany klucz {key}")
                conditions.append(prefix(value) if value else "")
            rules.append(
                TransferRule(
                    prefix(row["from_stop_id"]),
                    prefix(row["to_stop_id"]),
                    kind,
                    minimum,
                    *conditions,
                )
            )
    return Timetable(
        tuple(
            sorted(
                records,
                key=lambda t: (t.stops[0].departure_s, t.trip_id, t.service_date),
            )
        ),
        result_stops,
        tuple(rules),
        (
            {
                "path": str(path),
                "namespace": namespace,
                "allow_driver_request": allow_driver_request,
                "sha256": hashlib.sha256(raw).hexdigest(),
            },
        ),
    )


def load_stop_definitions(
    path: Path, namespace: str, stop_ids: set[str]
) -> dict[str, Stop]:
    """Odczytuje jawnie wybrane definicje słupków bez importowania ich oferty.

    Odczyt metadanych z późniejszego archiwum nie dowodzi obsługi słupka we
    wcześniejszym dniu. Zastosowanie do linii hipotetycznej wymaga jawnego
    wskazania takiej roli i pochodzenia w protokole przygotowania/zamrożenia.

    Args:
        path: ZIP zawierający stops.txt; wywołujący sprawdza jego SHA.
        namespace: Przestrzeń nazw bez dwukropka, np. A.
        stop_ids: Niepusty zbiór dokładnych, nieprefiksowanych identyfikatorów.
            Jeżeli słupek ma parent_station, rodzic też musi należeć do zbioru.

    Returns:
        Wybrane definicje Stop z identyfikatorami z przestrzenią nazw, bez kursów.

    Raises:
        ValueError: Brak tabeli/kolumn/słupka, błędne klucze, współrzędne lub
            niekompletna bądź cykliczna hierarchia wybranych słupków.
    """
    if (
        not re.fullmatch(r"[A-Za-z0-9_-]+", namespace)
        or not stop_ids
        or any(not isinstance(v, str) or not v for v in stop_ids)
    ):
        raise ValueError("Niepoprawne żądanie definicji słupków")
    with zipfile.ZipFile(path) as archive:
        if archive.namelist().count("stops.txt") != 1:
            raise ValueError("Brak jednoznacznej tabeli definicji słupków")
        frame = pd.read_csv(archive.open("stops.txt"), dtype=str, keep_default_na=False)
    if not {"stop_id", "stop_name", "stop_lat", "stop_lon"} <= set(frame):
        raise ValueError("Brak kolumn definicji słupków")
    _unique(frame, "stop_id")
    selected = frame.loc[frame.stop_id.isin(stop_ids)]
    if set(selected.stop_id) != stop_ids:
        raise ValueError("Brak wybranej definicji słupka")
    result = {}
    for row in selected.itertuples(index=False):
        lat, lon = float(row.stop_lat), float(row.stop_lon)
        if (
            not math.isfinite(lat)
            or not math.isfinite(lon)
            or not -90 <= lat <= 90
            or not -180 <= lon <= 180
        ):
            raise ValueError("Błędne współrzędne definicji słupka")
        parent = getattr(row, "parent_station", "")
        if parent and parent not in stop_ids:
            raise ValueError("Niekompletna hierarchia definicji słupków")
        sid = f"{namespace}:{row.stop_id}"
        result[sid] = Stop(
            sid,
            row.stop_name,
            lat,
            lon,
            getattr(row, "stop_code", ""),
            f"{namespace}:{parent}" if parent else "",
        )
    for sid in result:
        seen = set()
        node = sid
        while node:
            if node in seen:
                raise ValueError("Cykliczna hierarchia definicji słupków")
            seen.add(node)
            node = result[node].parent_station
    return result
