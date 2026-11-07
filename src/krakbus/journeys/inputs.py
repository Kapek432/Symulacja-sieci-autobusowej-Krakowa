"""Kontrola kompletności, pochodzenia i integralności wejść porównania podróży."""

import hashlib
import json
import math
from collections import Counter
from dataclasses import asdict
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.codec import read_timetable, read_walking
from krakbus.journeys.gtfs import load_feed, load_stop_definitions
from krakbus.journeys.models import Limits
from krakbus.journeys.router import JourneyRouter

VARIANTS = ("baseline", "new_line", "strengthening")


def file_sha(path):
    """Zwraca SHA-256 treści pliku wejściowego lub wynikowego.

    Args:
        path: Istniejący plik.

    Returns:
        Sześćdziesięcioczteroznakowy skrót szesnastkowy.
    """
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _fingerprint(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


def _start(day):
    return datetime.combine(date.fromisoformat(day), time(), ZoneInfo("Europe/Warsaw"))


def query_departure(day: str, clock_s: int) -> float:
    """Zwraca chwilę rozpoczęcia według lokalnego zegara, także przy zmianie czasu.

    Args:
        day: Lokalna data zapytania ISO YYYY-MM-DD.
        clock_s: Sekundy zegarowe od lokalnej północy, przed końcem doby.

    Returns:
        Sekundy epoki UTC odpowiadające lokalnej godzinie.

    Raises:
        ValueError: Niepoprawna data lub sekunda doby.
    """
    if (
        not isinstance(clock_s, int)
        or isinstance(clock_s, bool)
        or not 0 <= clock_s < 86400
    ):
        raise ValueError("Niepoprawna godzina zapytania")
    return (_start(day) + timedelta(seconds=clock_s)).timestamp()


def _trip_map(table):
    return {(v.trip_id, v.service_date): asdict(v) for v in table.trips}


def _budget(table, blocks, original):
    added = {
        v.trip_id: v for v in table.trips if (v.trip_id, v.service_date) not in original
    }
    assigned = [tid for ids in blocks.values() for tid in ids]
    if (
        len(assigned) != len(set(assigned))
        or set(assigned) != set(added)
        or any(not ids for ids in blocks.values())
    ):
        raise ValueError("Każdy dodatkowy kurs wymaga dokładnie jednego bloku")
    return (
        sum(
            max(added[tid].stops[-1].arrival_s for tid in ids)
            - min(added[tid].stops[0].departure_s for tid in ids)
            for ids in blocks.values()
        )
        / 3600
    )


def _verify_plans(table, files, day):
    trips = pd.read_parquet(files["trips"])
    stops = pd.read_parquet(files["stops"]).sort_values("stop_sequence")
    actual = {
        v.trip_id.removeprefix("A:"): v
        for v in table.trips
        if v.trip_id.startswith("A:") and v.service_date.isoformat() == day
    }
    if set(actual) != set(trips.trip_id.astype(str)):
        raise ValueError("Kursy A różnią się od zamrożonego planu S6")
    if trips.trip_id.astype(str).duplicated().any() or set(
        stops.trip_id.astype(str)
    ) != set(actual):
        raise ValueError("Niepoprawne klucze źródłowego planu")
    for row in trips.itertuples(index=False):
        if actual[str(row.trip_id)].route_id != f"A:{row.route_id}":
            raise ValueError("Linia A różni się od źródłowego planu S6")
    epoch = (
        datetime.combine(date.fromisoformat(day), time(12), ZoneInfo("Europe/Warsaw"))
        .astimezone(UTC)
        .timestamp()
        - 43200
    )
    for tid, group in stops.groupby("trip_id"):
        values = actual[str(tid)]
        expected = [
            (f"A:{s.stop_id}", epoch + s.arr_s, epoch + s.dep_s)
            for s in group.itertuples(index=False)
        ]
        if (
            values.service_date.isoformat() != day
            or [(s.stop_id, s.arrival_s, s.departure_s) for s in values.stops]
            != expected
        ):
            raise ValueError("Obsługi A różnią się od zamrożonego planu S6")


def freeze_inputs(protocol_path: Path, output: Path) -> dict:
    """Sprawdza pełny kontrakt danych i zapisuje nowy manifest zamrożenia.

    Args:
        protocol_path: YAML s83-inputs-v1: mode full/smoke, days, limits, points,
            relations, window_s, step_s, walking, audits, sources i datasets.
            Sources mapuje dzień i A/M/T na ZIP, datasets dzień i trzy warianty
            na JSON formatu read_timetable. Walking jest ścieżką wspólnego grafu
            albo słownikiem dzień -> ścieżka grafu z danej daty. Ścieżki są
            względem protokołu.
            Full wymaga również s6_run oraz plan_sources dnia/wariantu.
        output: Nowy katalog zamrożenia; istniejący manifest nie jest nadpisywany.

    Returns:
        Manifest ze skrótami źródeł, kodu i konfiguracji oraz fingerprint.

    Raises:
        ValueError: Niekompletne dane, niewykonany audyt, zmienione oryginalne
            kursy, niespójne źródła albo istniejące zamrożenie.
        TypeError: Polityka zgłoszenia kierowcy nie jest wartością logiczną.
    """
    protocol_path, output = Path(protocol_path).resolve(), Path(output)
    if (output / "manifest.json").exists():
        raise ValueError("Zamrożenie już istnieje; użyj nowej wersji katalogu")
    raw = yaml.safe_load(protocol_path.read_text())
    config = yaml.safe_load(DEFAULT_CONFIG.read_text())["journeys"]
    required = {
        "schema",
        "mode",
        "days",
        "limits",
        "points",
        "relations",
        "window_s",
        "step_s",
        "walking",
        "audits",
        "sources",
        "datasets",
    }
    if not isinstance(raw, dict) or not required <= raw.keys():
        raise ValueError("Brak wymaganych pól protokołu")
    if raw.get("schema") != "s83-inputs-v1" or raw.get("mode") not in ["full", "smoke"]:
        raise ValueError("Niepoprawny schemat lub tryb wejść")
    tolerance = raw.setdefault(
        "equal_time_tolerance_s", config["equal_time_tolerance_s"]
    )
    if (
        not isinstance(tolerance, (int, float))
        or not math.isfinite(tolerance)
        or tolerance < 0
        or (raw["mode"] == "full" and tolerance != config["equal_time_tolerance_s"])
    ):
        raise ValueError("Niepoprawna tolerancja remisu")
    if not isinstance(raw.get("allow_driver_request", False), bool):
        raise TypeError("Polityka zgłoszenia kierowcy musi być logiczna")
    days = raw.get("days", [])
    if not days or len(set(days)) != len(days):
        raise ValueError("Niepoprawna lista dni")
    for day in days:
        date.fromisoformat(day)
    limits = Limits(**raw["limits"])
    lo, hi = raw["window_s"]
    step = raw["step_s"]
    if (
        not isinstance(step, int)
        or isinstance(step, bool)
        or step <= 0
        or not 0 <= lo < hi <= 86400
        or not all(isinstance(v, int) for v in [lo, hi])
    ):
        raise ValueError("Niepoprawna siatka zapytań")
    if any(
        raw.get("audits", {}).get(k) is not True
        for k in ["points", "walking", "overlap", "historical"]
    ):
        raise ValueError("Brak jawnego audytu punktów, dojść, przecięcia ofert lub dat")
    if raw["mode"] == "full" and (
        days != config["expected_days"]
        or raw["window_s"] != config["window_s"]
        or step != config["step_s"]
        or asdict(limits) != config["limits"]
    ):
        raise ValueError("Pełny przebieg wymaga całego zatwierdzonego protokołu")
    points, relations = raw["points"], raw["relations"]
    if (
        not points
        or not relations
        or len({v["id"] for v in relations}) != len(relations)
    ):
        raise ValueError("Niepoprawne punkty lub identyfikatory relacji")
    for point in points.values():
        if (
            not math.isfinite(point["lat"])
            or not math.isfinite(point["lon"])
            or not -90 <= point["lat"] <= 90
            or not -180 <= point["lon"] <= 180
        ):
            raise ValueError("Niepoprawne współrzędne punktu")
    for relation in relations:
        if (
            relation["origin"] not in points
            or relation["destination"] not in points
            or relation["role"] not in ["main", "control"]
        ):
            raise ValueError("Niepoprawna relacja")
    if raw["mode"] == "full":
        pairs = {(v["origin"], v["destination"]) for v in relations}
        wanted = {
            (a, b)
            for x in ["campus", "przybyszewskiego", "plac"]
            for a, b in [(x, "arena"), ("arena", x)]
        }
        if pairs != wanted or len(relations) != 6:
            raise ValueError("Pełny przebieg wymaga sześciu skierowanych relacji")
    files = {
        str(protocol_path): file_sha(protocol_path),
        str(DEFAULT_CONFIG.resolve()): file_sha(DEFAULT_CONFIG),
    }

    def resolve(value):
        path = (protocol_path.parent / value).resolve()
        if not path.is_file():
            raise ValueError(f"Brak wejścia: {path}")
        files[str(path)] = file_sha(path)
        return str(path)

    additional_stops = {}
    for item in raw.get("additional_stop_sources", []):
        if (
            item.get("purpose") != "hypothetical_definition"
            or item.get("namespace") != "A"
            or not isinstance(item.get("stop_ids"), list)
        ):
            raise ValueError("Niepoprawne źródło dodatkowych definicji słupków")
        item["path"] = resolve(item["path"])
        if file_sha(item["path"]) != item.get("sha256"):
            raise ValueError("Niezgodny SHA dodatkowych definicji słupków")
        for sid, stop in load_stop_definitions(
            Path(item["path"]), "A", set(item["stop_ids"])
        ).items():
            if sid in additional_stops and additional_stops[sid] != stop:
                raise ValueError("Sprzeczne dodatkowe definicje słupków")
            additional_stops[sid] = stop
    if isinstance(raw["walking"], dict):
        if set(raw["walking"]) != set(days):
            raise ValueError("Brak grafu dojść dla dnia")
        raw["walking"] = {day: resolve(raw["walking"][day]) for day in days}
    else:
        raw["walking"] = resolve(raw["walking"])
    walking_paths = (
        raw["walking"]
        if isinstance(raw["walking"], dict)
        else dict.fromkeys(days, raw["walking"])
    )
    if raw["mode"] == "full":
        raw["s6_run"] = resolve(raw["s6_run"])
        if file_sha(raw["s6_run"]) != config["s6_run_sha256"]:
            raise ValueError("Inna tożsamość zamrożonego S6")
    plan_snapshot = None
    if raw["mode"] == "full":
        snapshot_path = (
            Path(raw["s6_run"]).parent / "partitions" / "plans" / "snapshot.json"
        )
        raw["s6_plans_snapshot"] = resolve(str(snapshot_path))
        if file_sha(snapshot_path) != config["s6_plans_sha256"]:
            raise ValueError("Inna tożsamość snapshotu planów S6")
        plan_snapshot = json.loads(snapshot_path.read_text())["files"]
        kind = raw.setdefault("analysis_kind", "primary")
        headway = raw.setdefault("headway_s", config["primary_headway_s"])
        if (
            kind not in ["primary", "sensitivity"]
            or not isinstance(headway, int)
            or headway <= 0
            or (kind == "primary" and headway != config["primary_headway_s"])
        ):
            raise ValueError("Niepoprawna oferta analizy S6")
    budgets = {}
    for day in days:
        walking = read_walking(
            Path(walking_paths[day]), reject_trial=raw["mode"] == "full"
        )
        if any(v["node"] not in walking.nodes for v in points.values()):
            raise ValueError(f"Punkt bez przyłączenia do grafu dnia {day}")
        sources = raw.get("sources", {}).get(day, {})
        if set(sources) != {"A", "M", "T"}:
            raise ValueError("Brak źródła A/M/T dla dnia")
        source_tables = {}
        start = _start(day) + timedelta(seconds=lo)
        end = _start(day) + timedelta(seconds=hi + limits.horizon_s)
        for ns in ["A", "M", "T"]:
            sources[ns] = resolve(sources[ns])
            source_tables[ns] = load_feed(
                Path(sources[ns]),
                ns,
                start,
                end,
                allow_driver_request=raw.get("allow_driver_request", False),
            )
            if raw["mode"] == "full" and not source_tables[ns].trips:
                raise ValueError("Brak aktywnej oferty w źródle dnia")
        if (
            raw["mode"] == "full"
            and len({files[path] for path in sources.values()}) != 3
        ):
            raise ValueError("Powtórzony zestaw pod różnymi operatorami")
        variants = raw.get("datasets", {}).get(day, {})
        if set(variants) != set(VARIANTS):
            raise ValueError("Brak wariantu dnia")
        tables = {}
        blocks = {}
        for variant in VARIANTS:
            variants[variant] = resolve(variants[variant])
            tables[variant], blocks[variant] = read_timetable(Path(variants[variant]))
            JourneyRouter(tables[variant], walking)
            if raw["mode"] == "full":
                plan = raw.get("plan_sources", {}).get(day, {}).get(variant, {})
                if set(plan) not in [{"trips", "stops"}, {"trips", "stops", "lineage"}]:
                    raise ValueError("Brak źródłowego planu S6")
                tag = f"{day}-{variant}" + (
                    "" if variant == "baseline" else f"-{raw['headway_s']}"
                )
                for key in plan:
                    plan[key] = resolve(plan[key])
                    name = f"{tag}-{key}.parquet"
                    if Path(plan[key]).name != name or file_sha(
                        plan[key]
                    ) != plan_snapshot.get(name):
                        raise ValueError(
                            "Plan nie pochodzi z przypiętego snapshotu S6 lub ma inny dzień/odstęp"
                        )
                _verify_plans(tables[variant], plan, day)
        expected_rules = Counter(
            rule for table in source_tables.values() for rule in table.transfer_rules
        )
        if Counter(tables["baseline"].transfer_rules) != expected_rules:
            raise ValueError("Reguły przesiadek różnią się od źródeł GTFS")
        if raw["mode"] == "full":
            # Plan S6 obejmuje całą dobę, więc flagi wymagają także kursów
            # poza oknem zapytań. Czasy nadal pochodzą z przypiętych planów.
            a_trips = [
                t
                for t in tables["baseline"].trips
                if t.trip_id.startswith("A:") and t.service_date.isoformat() == day
            ]
            source_a = load_feed(
                Path(sources["A"]),
                "A",
                datetime.fromtimestamp(
                    min(t.stops[0].departure_s for t in a_trips) - 1, UTC
                ),
                datetime.fromtimestamp(
                    max(t.stops[-1].arrival_s for t in a_trips) + 1, UTC
                ),
                allow_driver_request=raw.get("allow_driver_request", False),
            )
            raw_a = {(t.trip_id, t.service_date): t for t in source_a.trips}

            def flags(trip):
                return [(v.stop_id, v.pickup, v.dropoff) for v in trip.stops]

            original_a = {(t.trip_id, t.service_date) for t in a_trips}
            for trip in a_trips:
                source_trip = raw_a.get((trip.trip_id, trip.service_date))
                if source_trip is None or flags(trip) != flags(source_trip):
                    raise ValueError("Obsługa pasażerów A różni się od źródła GTFS")
            for variant in ["new_line", "strengthening"]:
                plan = raw["plan_sources"][day][variant]
                if "lineage" not in plan:
                    raise ValueError("Brak pochodzenia dodatkowych kursów")
                lineage = pd.read_parquet(plan["lineage"])
                if lineage.trip_id.astype(str).duplicated().any():
                    raise ValueError("Powtórzone pochodzenie kursu")
                donors = lineage.set_index(lineage.trip_id.astype(str))
                for trip in tables[variant].trips:
                    if (
                        not trip.trip_id.startswith("A:")
                        or (trip.trip_id, trip.service_date) in original_a
                        or trip.service_date.isoformat() != day
                    ):
                        continue
                    tid = trip.trip_id.removeprefix("A:")
                    if tid not in donors.index:
                        raise ValueError("Brak pochodzenia dodatkowego kursu")
                    if variant == "strengthening":
                        donor = raw_a.get(
                            (
                                "A:" + str(donors.loc[tid, "source_trip_id"]),
                                trip.service_date,
                            )
                        )
                        if donor is None or flags(trip) != flags(donor):
                            raise ValueError(
                                "Obsługa dodatkowego kursu różni się od dawcy"
                            )
                    elif raw.get("new_line_flag_policy") != "regular_intermediate" or [
                        (v.pickup, v.dropoff) for v in trip.stops
                    ] != [
                        (i < len(trip.stops) - 1, i > 0) for i in range(len(trip.stops))
                    ]:
                        raise ValueError(
                            "Brak zgodności z jawną polityką obsługi nowej linii"
                        )
        original = _trip_map(tables["baseline"])
        if any(not k[0].startswith(("A:", "M:", "T:")) for k in original):
            raise ValueError("Niezarejestrowane źródło oferty")
        expected_stops = {
            k: v for table in source_tables.values() for k, v in table.stops.items()
        }
        for sid, stop in additional_stops.items():
            if sid in expected_stops and expected_stops[sid] != stop:
                raise ValueError("Sprzeczne źródłowe i dodatkowe definicje słupków")
            expected_stops[sid] = stop
        if tables["baseline"].stops != expected_stops:
            raise ValueError("Słupki niezgodne ze źródłem GTFS lub jawnymi definicjami")
        # Kursy A z poprzednich dat usług uzupełniają plan dnia D, bez zmiany S6.
        previous_actual = {
            k: v
            for k, v in original.items()
            if k[0].startswith("A:") and k[1].isoformat() != day
        }
        previous_expected = {
            k: v
            for k, v in _trip_map(source_tables["A"]).items()
            if k[1].isoformat() != day
        }
        if previous_actual != previous_expected:
            raise ValueError("Niezgodne kursy A spoza daty planu S6")
        if blocks["baseline"]:
            raise ValueError("Baseline nie ma dodatkowych bloków")
        for ns in ["M", "T"]:
            expected = _trip_map(source_tables[ns])
            actual = {k: v for k, v in original.items() if k[0].startswith(ns + ":")}
            if actual != expected:
                raise ValueError("Oferta M/T niezgodna z importem źródła")
        costs = {}
        for variant, table in tables.items():
            actual = _trip_map(table)
            if (
                any(actual.get(k) != v for k, v in original.items())
                or table.stops != tables["baseline"].stops
                or table.transfer_rules != tables["baseline"].transfer_rules
            ):
                raise ValueError(
                    "Oryginalna oferta lub słupki różnią się między wariantami"
                )
            if any(not k[0].startswith("A:") for k in actual.keys() - original.keys()):
                raise ValueError("Dodatek zmienia ofertę M/T")
            costs[variant] = _budget(table, blocks[variant], original)
            if raw["mode"] == "full":
                plan_trips = pd.read_parquet(raw["plan_sources"][day][variant]["trips"])
                original_ids = {
                    k[0].removeprefix("A:")
                    for k in original
                    if k[0].startswith("A:") and k[1].isoformat() == day
                }
                added = plan_trips.loc[
                    ~plan_trips.trip_id.astype(str).isin(original_ids)
                ]
                if len(added):
                    grouped = added.groupby("block_key")
                    expected_hours = float(
                        (grouped.end_s.max() - grouped.start_s.min()).sum() / 3600
                    )
                else:
                    expected_hours = 0.0
                if abs(costs[variant] - expected_hours) > 1e-9:
                    raise ValueError("Budżet różni się od zapisanych obiegów S6")

        target = costs["new_line"]
        delta = costs["strengthening"] - target
        mismatch = abs(delta) / target if target else (0 if delta == 0 else math.inf)
        budgets[day] = {
            "occupied_hours": costs,
            "difference_hours": delta,
            "relative_mismatch": mismatch if math.isfinite(mismatch) else None,
            "budget_matched": mismatch <= config["budget_tolerance"],
        }
    for path in sorted(Path(__file__).parent.glob("*.py")):
        files[str(path.resolve())] = file_sha(path)
    result = {
        "schema": "s83-freeze-v1",
        "protocol": raw,
        "files": files,
        "budgets": budgets,
    }
    result["fingerprint"] = _fingerprint(result)
    output.mkdir(parents=True, exist_ok=True)
    temporary = output / "manifest.tmp"
    temporary.write_text(
        json.dumps(
            result, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False
        )
        + "\n"
    )
    temporary.replace(output / "manifest.json")
    return result


def validate_inputs(path: Path) -> dict:
    """Potwierdza tożsamość zamrożenia i wszystkich jego plików.

    Args:
        path: Katalog zamrożenia zawierający manifest.json.

    Returns:
        Zgodny manifest, bez pobierania lub naprawiania danych.

    Raises:
        ValueError: Zmiana źródła, kodu, konfiguracji albo manifestu.
    """
    data = json.loads((Path(path) / "manifest.json").read_text())
    fingerprint = data.get("fingerprint")
    unsigned = {k: v for k, v in data.items() if k != "fingerprint"}
    if data.get("schema") != "s83-freeze-v1" or fingerprint != _fingerprint(unsigned):
        raise ValueError("Niezgodny manifest zamrożenia")
    for name, expected in data["files"].items():
        if not Path(name).is_file() or file_sha(name) != expected:
            raise ValueError(f"Zmienione wejście: {name}")
    return data
