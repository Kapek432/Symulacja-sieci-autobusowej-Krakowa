"""Przygotowanie ofert S6 z przypiętych planów i jawnych archiwów A/M/T."""

import argparse
import hashlib
import json
import logging
import math
import zipfile
from collections import defaultdict
from dataclasses import asdict
from datetime import UTC, date, datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.codec import read_timetable
from krakbus.journeys.gtfs import load_feed, load_stop_definitions
from krakbus.journeys.inputs import (
    _budget,
    _trip_map,
    _verify_plans,
    file_sha,
    query_departure,
)
from krakbus.journeys.normalize import normalize_offer

log = logging.getLogger(__name__)


def _write(path, table, blocks):
    # Strumieniowanie ogranicza pamięć dla kilkuset tysięcy obsług na ofertę.
    with path.open("x") as stream:
        stream.write('{"trips":[')
        for i, trip in enumerate(table.trips):
            if i:
                stream.write(",")
            item = asdict(trip)
            item["service_date"] = trip.service_date.isoformat()
            json.dump(
                item, stream, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            )
        stream.write("],")
        rest = {
            "stops": {k: asdict(v) for k, v in table.stops.items()},
            "transfer_rules": [asdict(r) for r in table.transfer_rules],
            "sources": list(table.sources),
            "blocks": blocks,
        }
        stream.write(
            json.dumps(
                rest, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            )[1:]
        )


def _overlap(a, m):
    def signatures(table):
        result = defaultdict(list)
        for trip in table.trips:
            visits = [
                (
                    s.stop_id.split(":", 1)[1],
                    table.stops[s.stop_id].lat,
                    table.stops[s.stop_id].lon,
                    s.arrival_s,
                    s.departure_s,
                    s.pickup,
                    s.dropoff,
                )
                for s in trip.stops
            ]
            key = hashlib.sha256(json.dumps(visits).encode()).hexdigest()
            result[key].append([trip.trip_id, trip.service_date.isoformat()])
        return result

    left, right = signatures(a), signatures(m)
    return [{"A": left[k], "M": right[k]} for k in sorted(left.keys() & right.keys())]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--headway-s", type=int, default=None)
    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    spec_path = args.spec.resolve()
    spec = yaml.safe_load(spec_path.read_text())
    cfg = yaml.safe_load(args.config.read_text())["journeys"]
    if (
        spec.get("schema") != "s83-preparation-v1"
        or spec.get("days") != cfg["expected_days"]
    ):
        raise ValueError("Niepoprawny zakres specyfikacji przygotowania")
    headway = cfg["primary_headway_s"] if args.headway_s is None else args.headway_s
    if headway <= 0:
        raise ValueError("Niepoprawny odstęp oferty")
    files = {
        str(spec_path): file_sha(spec_path),
        str(args.config.resolve()): file_sha(args.config),
    }

    def pinned(value, expected):
        path = (spec_path.parent / value).resolve()
        if file_sha(path) != expected:
            raise ValueError(f"Niezgodny SHA wejścia: {path}")
        files[str(path)] = expected
        return path

    run = pinned(spec["s6_run"], cfg["s6_run_sha256"])
    plans = run.parent / "partitions" / "plans"
    snapshot = pinned(str(plans / "snapshot.json"), cfg["s6_plans_sha256"])
    hashes = json.loads(snapshot.read_text())["files"]
    sources, plan_files = {}, {}
    for day in spec["days"]:
        if set(spec["sources"][day]) != {"A", "M", "T"}:
            raise ValueError("Brak źródła A/M/T")
        sources[day] = {
            ns: pinned(v["path"], v["sha256"]) for ns, v in spec["sources"][day].items()
        }
        plan_files[day] = {}
        for variant in ["baseline", "new_line", "strengthening"]:
            tag = f"{day}-{variant}" + ("" if variant == "baseline" else f"-{headway}")
            kinds = ["trips", "stops"] + ([] if variant == "baseline" else ["lineage"])
            plan_files[day][variant] = {
                kind: pinned(
                    str(plans / f"{tag}-{kind}.parquet"),
                    hashes[f"{tag}-{kind}.parquet"],
                )
                for kind in kinds
            }
    additional_stops = {}
    additional_sources = []
    for item in spec.get("additional_stop_sources", []):
        if (
            item.get("purpose") != "hypothetical_definition"
            or item.get("namespace") != "A"
        ):
            raise ValueError("Niepoprawna rola dodatkowych definicji")
        path = pinned(item["path"], item["sha256"])
        for sid, stop in load_stop_definitions(
            path, "A", set(item["stop_ids"])
        ).items():
            if sid in additional_stops and additional_stops[sid] != stop:
                raise ValueError("Sprzeczne dodatkowe definicje słupków")
            additional_stops[sid] = stop
        additional_sources.append({**item, "path": str(path)})
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=False)
    manifest = {
        "schema": "s83-prepared-offers-v1",
        "full_comparison_ready": False,
        "headway_s": headway,
        "datasets": {},
        "sources": {d: {ns: str(p) for ns, p in v.items()} for d, v in sources.items()},
        "plan_sources": {
            d: {v: {k: str(p) for k, p in f.items()} for v, f in vs.items()}
            for d, vs in plan_files.items()
        },
        "s6_run": str(run),
        "additional_stop_sources": additional_sources,
        "new_line_flag_policy": "regular_intermediate",
        "allow_driver_request": True,
        "audits": {},
        "files": files,
    }
    for day in spec["days"]:
        log.info("Przygotowanie %s: import A/M/T", day)
        day_date = date.fromisoformat(day)
        epoch = (
            datetime.combine(day_date, time(12), ZoneInfo("Europe/Warsaw"))
            .astimezone(UTC)
            .timestamp()
            - 43200
        )
        start = query_departure(day, cfg["window_s"][0])
        end = query_departure(day, cfg["window_s"][1]) + cfg["limits"]["horizon_s"]
        baseline = pd.read_parquet(plan_files[day]["baseline"]["trips"])
        a = load_feed(
            sources[day]["A"],
            "A",
            datetime.fromtimestamp(epoch + baseline.start_s.min() - 1, UTC),
            datetime.fromtimestamp(epoch + baseline.end_s.max() + 1, UTC),
            allow_driver_request=True,
        )
        common = {
            ns: load_feed(
                sources[day][ns],
                ns,
                datetime.fromtimestamp(start, UTC),
                datetime.fromtimestamp(end, UTC),
                allow_driver_request=True,
            )
            for ns in ["M", "T"]
        }
        if any(not table.trips for table in common.values()):
            raise ValueError("Brak aktywnej wspólnej oferty M/T")
        candidates = _overlap(a, common["M"])
        names = {}
        for ns in ["A", "M"]:
            with zipfile.ZipFile(sources[day][ns]) as z:
                routes = pd.read_csv(
                    z.open("routes.txt"), dtype=str, keep_default_na=False
                )
                names[ns] = set(routes.get("route_short_name", routes.route_id))
        audit = {
            "shared_route_short_names": sorted(names["A"] & names["M"]),
            "exact_sequence_candidates": candidates,
            "offers": {},
            "occupied_hours": {},
        }
        manifest["datasets"][day] = {}
        original = None
        for variant in ["baseline", "new_line", "strengthening"]:
            f = plan_files[day][variant]
            table, blocks = normalize_offer(
                pd.read_parquet(f["trips"]),
                pd.read_parquet(f["stops"]),
                service_day=day_date,
                a_source=a,
                common_sources=common,
                variant=variant,
                horizon_start_s=start,
                horizon_end_s=end,
                lineage=pd.read_parquet(f["lineage"]) if "lineage" in f else None,
                new_line_flag_policy="regular_intermediate",
                additional_stops=additional_stops,
            )
            _verify_plans(table, f, day)
            if variant == "baseline":
                original = _trip_map(table)
            else:
                actual = _trip_map(table)
                if any(actual.get(k) != v for k, v in original.items()):
                    raise ValueError("Wariant zmienia oryginalną ofertę")
            cost = _budget(table, blocks, original)
            target = output / f"{day}-{variant}.json"
            _write(target, table, blocks)
            # Kontrola kontraktu konsumenta, a nie tylko serializacji własnego obiektu.
            decoded, decoded_blocks = read_timetable(target)
            if decoded != table or decoded_blocks != blocks:
                raise ValueError("Niezgodny odczyt znormalizowanej oferty")
            files[str(target)] = file_sha(target)
            manifest["datasets"][day][variant] = str(target)
            audit["occupied_hours"][variant] = cost
            audit["offers"][variant] = {
                "trips": len(table.trips),
                "stops": len(table.stops),
                "added_trips": sum(map(len, blocks.values())),
                "added_blocks": len(blocks),
            }
            log.info(
                "%s %s: %d kursów, %d dodatkowych",
                day,
                variant,
                len(table.trips),
                sum(map(len, blocks.values())),
            )
        target = audit["occupied_hours"]["new_line"]
        delta = audit["occupied_hours"]["strengthening"] - target
        mismatch = abs(delta) / target if target else (0 if delta == 0 else math.inf)
        audit["budget_matched"] = mismatch <= cfg["budget_tolerance"]
        audit["relative_budget_mismatch"] = (
            mismatch if math.isfinite(mismatch) else None
        )
        manifest["audits"][day] = audit
    for path in (
        Path(__file__)
        .resolve()
        .parents[2]
        .joinpath("src/krakbus/journeys")
        .glob("*.py")
    ):
        files[str(path)] = file_sha(path)
    files[str(Path(__file__).resolve())] = file_sha(__file__)
    (output / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    )


if __name__ == "__main__":
    main()
