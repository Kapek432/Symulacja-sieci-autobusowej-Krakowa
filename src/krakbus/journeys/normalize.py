"""Adaptacja zapisanych planów S6 do intermodalnego porównania podróży."""

import math
from datetime import UTC, date, datetime, time
from itertools import pairwise
from zoneinfo import ZoneInfo

import pandas as pd

from krakbus.journeys.models import Stop, StopTime, Timetable, Trip


def normalize_offer(
    plan_trips: pd.DataFrame,
    plan_stops: pd.DataFrame,
    *,
    service_day: date,
    a_source: Timetable,
    common_sources: dict[str, Timetable],
    variant: str,
    horizon_start_s: float,
    horizon_end_s: float,
    lineage: pd.DataFrame | None = None,
    new_line_flag_policy: str | None = None,
    additional_stops: dict[str, Stop] | None = None,
) -> tuple[Timetable, dict[str, list[str]]]:
    """Łączy plan A z niezmienionymi M/T i flagami historycznych dawców.

    Args:
        plan_trips: Zapisany Parquet planu: trip_id, route_id, block_key,
            start_s i end_s w sekundach doby usług GTFS. Zawiera wszystkie
            oryginalne kursy A dnia oraz wyłącznie dodatki danego wariantu.
        plan_stops: Obsługi trip_id/stop_sequence/stop_id/arr_s/dep_s;
            stop_sequence jest porządkowany liczbowo, czasy to sekundy GTFS.
        service_day: Data usług planu, niezależna od kalendarzowej daty po 24:00.
        a_source: Import A obejmujący wszystkie kursy dnia planu oraz wcześniejsze
            daty usług przecinające horyzont zapytań. Flagi i słupki są źródłowe.
        common_sources: Dokładnie M i T, już zaimportowane w horyzoncie porównania.
            Ich kursy, słupki i reguły pozostają niezmienione.
        variant: baseline, new_line lub strengthening.
        horizon_start_s: Początek horyzontu zapytań jako sekundy epoki UTC.
        horizon_end_s: Koniec horyzontu UTC, włącznie; start musi być wcześniejszy.
        lineage: trip_id/source_trip_id/action z zapisanego planu; dodane kursy
            mają action=inserted. Wzmocnienie wskazuje istniejącego dawcę A.
        new_line_flag_policy: Dla nowej linii wymagane regular_intermediate:
            pierwszy słupek tylko wsiadanie, ostatni tylko wysiadanie, środek oba.
        additional_stops: Jawne dodatkowe definicje A dla hipotetycznej linii;
            wywołujący potwierdza ich pochodzenie. Nie zastępują metadanych
            istniejących słupków ani źródłowych flag oryginalnych kursów.

    Returns:
        Rozkład z pełnym planem A dnia i dodatkowymi datami usług A w horyzoncie,
        wspólnymi M/T oraz słownik dodatkowy block_key -> dodatkowe trip_id.
        Czasy wyjściowe są sekundami epoki UTC według południa GTFS minus 12 h.
        To adaptacja danych, nie audyt nakładania ofert ani pełne zamrożenie.
        Wywołujący musi wcześniej sprawdzić SHA planów i źródeł.

    Raises:
        ValueError: Brak oryginalnego kursu, dawcy lub słupka, zmiana linii/listy
            słupków, błędna chronologia/klucze, niejawna polityka nowej linii
            lub niespójne przestrzenie nazw.
    """
    if variant not in {"baseline", "new_line", "strengthening"} or set(
        common_sources
    ) != {"M", "T"}:
        raise ValueError("Niepoprawny wariant lub brak wspólnych źródeł M/T")
    if (
        not math.isfinite(horizon_start_s)
        or not math.isfinite(horizon_end_s)
        or horizon_end_s <= horizon_start_s
    ):
        raise ValueError("Niepoprawny horyzont normalizacji")
    a_stops = dict(a_source.stops)
    for sid, stop in (additional_stops or {}).items():
        if (
            not sid.startswith("A:")
            or stop.stop_id != sid
            or not math.isfinite(stop.lat)
            or not math.isfinite(stop.lon)
            or not -90 <= stop.lat <= 90
            or not -180 <= stop.lon <= 180
            or (sid in a_stops and a_stops[sid] != stop)
        ):
            raise ValueError("Sprzeczna dodatkowa definicja słupka A")
        a_stops[sid] = stop
    tables = {"A": a_source, **common_sources}
    for ns, table in tables.items():
        if any(
            not t.trip_id.startswith(ns + ":") or not t.route_id.startswith(ns + ":")
            for t in table.trips
        ) or any(
            not k.startswith(ns + ":") or k != v.stop_id for k, v in table.stops.items()
        ):
            raise ValueError("Niespójna przestrzeń nazw źródła")
        if len({(t.trip_id, t.service_date) for t in table.trips}) != len(table.trips):
            raise ValueError("Powtórzona realizacja źródłowa")
    if not {"trip_id", "route_id", "block_key", "start_s", "end_s"} <= set(
        plan_trips
    ) or not {"trip_id", "stop_id", "stop_sequence", "arr_s", "dep_s"} <= set(
        plan_stops
    ):
        raise ValueError("Brak kolumn zapisanego planu")
    trips, stops = plan_trips.copy(), plan_stops.copy()
    for frame in [trips, stops]:
        frame["trip_id"] = frame.trip_id.astype(str)
    if (
        trips.empty
        or trips.trip_id.eq("").any()
        or trips.trip_id.duplicated().any()
        or set(stops.trip_id) != set(trips.trip_id)
    ):
        raise ValueError("Niepoprawne klucze kursów planu")
    stops["stop_sequence"] = pd.to_numeric(stops.stop_sequence, errors="raise")
    if (
        not stops.stop_sequence.map(math.isfinite).all()
        or (stops.stop_sequence < 0).any()
        or (stops.stop_sequence % 1 != 0).any()
        or stops.duplicated(["trip_id", "stop_sequence"]).any()
    ):
        raise ValueError("Niepoprawna kolejność obsług planu")
    raw = {
        t.trip_id.removeprefix("A:"): t
        for t in a_source.trips
        if t.service_date == service_day
    }
    plan_ids = set(trips.trip_id)
    if (
        not raw
        or not set(raw) <= plan_ids
        or (variant == "baseline" and set(raw) != plan_ids)
    ):
        raise ValueError("Plan nie zachowuje kompletu oryginalnych kursów A")
    added = plan_ids - raw.keys()
    donors = {}
    if added:
        if lineage is None or not {"trip_id", "source_trip_id", "action"} <= set(
            lineage
        ):
            raise ValueError("Brak pochodzenia dodanych kursów")
        lineage = lineage.copy()
        lineage["trip_id"] = lineage.trip_id.astype(str)
        if (
            lineage.trip_id.duplicated().any()
            or set(lineage.loc[lineage.action.eq("inserted"), "trip_id"]) != added
        ):
            raise ValueError("Niespójne pochodzenie dodanych kursów")
        donors = lineage.set_index("trip_id").source_trip_id.to_dict()
    if variant == "new_line" and new_line_flag_policy != "regular_intermediate":
        raise ValueError("Wymagana jawna polityka obsługi nowej linii")
    epoch = (
        datetime.combine(service_day, time(12), ZoneInfo("Europe/Warsaw"))
        .astimezone(UTC)
        .timestamp()
        - 43200
    )
    grouped = {
        tid: g.sort_values("stop_sequence") for tid, g in stops.groupby("trip_id")
    }
    planned, blocks = [], {}
    for row in trips.itertuples(index=False):
        group = grouped[row.trip_id]
        visits = [
            ("A:" + str(v.stop_id), float(v.arr_s), float(v.dep_s))
            for v in group.itertuples(index=False)
        ]
        if (
            len(visits) < 2
            or any(
                not math.isfinite(arr) or not math.isfinite(dep) or arr < 0 or dep < arr
                for _, arr, dep in visits
            )
            or any(b[1] < a[2] for a, b in pairwise(visits))
        ):
            raise ValueError("Niepoprawna chronologia planu")
        if any(sid not in a_stops for sid, _, _ in visits):
            raise ValueError("Nieznany słupek w planie A")
        if not math.isclose(
            float(row.start_s), visits[0][2], rel_tol=0, abs_tol=1e-6
        ) or not math.isclose(float(row.end_s), visits[-1][1], rel_tol=0, abs_tol=1e-6):
            raise ValueError("Granice kursu nie zgadzają się z obsługami")
        donor = raw.get(row.trip_id)
        if donor is None and variant == "strengthening":
            donor = raw.get(str(donors.get(row.trip_id)))
            if donor is None:
                raise ValueError("Brak źródłowego dawcy A")
        route_id = "A:" + str(row.route_id)
        if donor is not None:
            if route_id != donor.route_id or [v[0] for v in visits] != [
                v.stop_id for v in donor.stops
            ]:
                raise ValueError("Zmiana linii lub listy słupków źródłowego kursu")
            flags = [(v.pickup, v.dropoff) for v in donor.stops]
        else:
            flags = [(i < len(visits) - 1, i > 0) for i in range(len(visits))]
        planned.append(
            Trip(
                "A:" + row.trip_id,
                route_id,
                service_day,
                tuple(
                    StopTime(sid, epoch + arr, epoch + dep, pickup, dropoff)
                    for (sid, arr, dep), (pickup, dropoff) in zip(
                        visits, flags, strict=True
                    )
                ),
            )
        )
        if row.trip_id in added:
            block = str(row.block_key)
            if not block or pd.isna(row.block_key):
                raise ValueError("Dodany kurs bez bloku")
            blocks.setdefault(block, []).append("A:" + row.trip_id)
    previous = tuple(
        t
        for t in a_source.trips
        if t.service_date != service_day
        and t.stops[0].departure_s <= horizon_end_s
        and t.stops[-1].arrival_s >= horizon_start_s
    )
    combined = (
        tuple(planned)
        + previous
        + tuple(t for ns in ["M", "T"] for t in common_sources[ns].trips)
    )
    return Timetable(
        tuple(
            sorted(
                combined,
                key=lambda t: (t.stops[0].departure_s, t.trip_id, t.service_date),
            )
        ),
        {
            **a_stops,
            **{
                k: v
                for table in common_sources.values()
                for k, v in table.stops.items()
            },
        },
        tuple(r for table in tables.values() for r in table.transfer_rules),
        tuple(s for table in tables.values() for s in table.sources),
    ), blocks
