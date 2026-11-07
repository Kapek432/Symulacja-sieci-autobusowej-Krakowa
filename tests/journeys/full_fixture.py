"""Mały pełny kontrakt z zaufanym testowym snapshotem, bez danych zewnętrznych."""

import json
import zipfile
from dataclasses import asdict, replace
from datetime import UTC, datetime

import pandas as pd
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.gtfs import load_feed
from krakbus.journeys.inputs import file_sha
from krakbus.journeys.models import StopTime, Trip


def full_protocol(root, monkeypatch):
    from krakbus.journeys import inputs

    config = yaml.safe_load(DEFAULT_CONFIG.read_text())
    cfg = config["journeys"]
    run = root / "s6" / "run.json"
    run.parent.mkdir()
    run.write_text('{"test_identity":true}')
    plans = run.parent / "partitions" / "plans"
    plans.mkdir(parents=True)
    cfg["s6_run_sha256"] = file_sha(run)
    p = {
        "schema": "s83-inputs-v1",
        "mode": "full",
        "days": cfg["expected_days"],
        "limits": cfg["limits"],
        "window_s": cfg["window_s"],
        "step_s": cfg["step_s"],
        "s6_run": str(run),
        "sources": {},
        "datasets": {},
        "plan_sources": {},
        "audits": {k: True for k in ["points", "walking", "overlap", "historical"]},
        "points": {},
        "relations": [],
        "new_line_flag_policy": "regular_intermediate",
    }
    for name in ["campus", "przybyszewskiego", "plac", "arena"]:
        p["points"][name] = {
            "node": "A:b" if name == "arena" else "A:a",
            "lat": 50,
            "lon": 20,
        }
    for name in ["campus", "przybyszewskiego", "plac"]:
        for a, b in [(name, "arena"), ("arena", name)]:
            p["relations"].append(
                {
                    "id": a + "-" + b,
                    "origin": a,
                    "destination": b,
                    "role": "main" if name == "campus" else "control",
                }
            )
    hashes = {}
    for day in p["days"]:
        tables = []
        p["sources"][day] = {}
        p["datasets"][day] = {}
        p["plan_sources"][day] = {}
        for ns in ["A", "M", "T"]:
            path = root / f"{day}-{ns}.zip"
            raw = {
                "agency.txt": f"agency_name,agency_timezone\n{ns},Europe/Warsaw\n",
                "routes.txt": "route_id,route_type\nr,3\n",
                "trips.txt": "trip_id,route_id,service_id\nt,r,s\n",
                "stops.txt": "stop_id,stop_name,stop_lat,stop_lon\na,A,50,20\nb,B,50.01,20\n",
                "calendar_dates.txt": f"service_id,date,exception_type\ns,{day.replace('-', '')},1\n",
                "stop_times.txt": "trip_id,stop_id,stop_sequence,arrival_time,departure_time,pickup_type,drop_off_type\nt,a,1,07:00:00,07:00:00,1,0\nt,b,2,07:10:00,07:10:00,0,1\n",
            }
            with zipfile.ZipFile(path, "w") as z:
                for name, value in raw.items():
                    z.writestr(name, value)
            p["sources"][day][ns] = str(path)
            tables.append(
                load_feed(
                    path,
                    ns,
                    datetime.fromisoformat(day).replace(tzinfo=UTC),
                    datetime.fromisoformat(day).replace(hour=23, tzinfo=UTC),
                )
            )
        stops = {k: asdict(s) for t in tables for k, s in t.stops.items()}
        base = [t for table in tables for t in table.trips]
        original = base[0]
        epoch = original.stops[0].arrival_s - 25200
        for variant in ["baseline", "new_line", "strengthening"]:
            ts = list(base)
            extra = []
            if variant == "new_line":
                v = Trip(
                    "A:extra-new",
                    "A:S6-AGH-ARENA",
                    original.service_date,
                    (
                        StopTime("A:a", epoch + 25230, epoch + 25230, True, False),
                        StopTime("A:b", epoch + 25320, epoch + 25320, False, True),
                    ),
                )
                ts.append(v)
                extra = [v]
            elif variant == "strengthening":
                v = replace(
                    original,
                    trip_id="A:extra-strength",
                    stops=tuple(
                        replace(
                            s,
                            arrival_s=s.arrival_s + 30,
                            departure_s=s.departure_s + 30,
                        )
                        for s in original.stops
                    ),
                )
                ts.append(v)
                extra = [v]
            dataset = root / f"{day}-{variant}.json"
            dataset.write_text(
                json.dumps(
                    {
                        "trips": [asdict(t) for t in ts],
                        "stops": stops,
                        "blocks": {t.trip_id: [t.trip_id] for t in extra},
                        "transfer_rules": [],
                    },
                    default=str,
                )
            )
            p["datasets"][day][variant] = str(dataset)
            tag = f"{day}-{variant}" + ("" if variant == "baseline" else "-900")
            paths = {}
            rows = []
            visits = []
            for t in ts:
                if not t.trip_id.startswith("A:"):
                    continue
                tid = t.trip_id.removeprefix("A:")
                rows.append(
                    {
                        "trip_id": tid,
                        "route_id": t.route_id.removeprefix("A:"),
                        "start_s": t.stops[0].departure_s - epoch,
                        "end_s": t.stops[-1].arrival_s - epoch,
                        "block_key": tid,
                    }
                )
                visits.extend(
                    {
                        "trip_id": tid,
                        "stop_id": s.stop_id.removeprefix("A:"),
                        "stop_sequence": i + 1,
                        "arr_s": s.arrival_s - epoch,
                        "dep_s": s.departure_s - epoch,
                    }
                    for i, s in enumerate(t.stops)
                )
            for name, frame in [
                ("trips", pd.DataFrame(rows)),
                ("stops", pd.DataFrame(visits)),
            ]:
                path = plans / f"{tag}-{name}.parquet"
                frame.to_parquet(path, index=False)
                paths[name] = str(path)
                hashes[path.name] = file_sha(path)
            if extra:
                path = plans / f"{tag}-lineage.parquet"
                pd.DataFrame(
                    [
                        {
                            "trip_id": t.trip_id.removeprefix("A:"),
                            "source_trip_id": "t"
                            if variant == "strengthening"
                            else None,
                            "action": "inserted",
                        }
                        for t in extra
                    ]
                ).to_parquet(path, index=False)
                paths["lineage"] = str(path)
                hashes[path.name] = file_sha(path)
            p["plan_sources"][day][variant] = paths
    snapshot = plans / "snapshot.json"
    snapshot.write_text(json.dumps({"files": hashes}))
    cfg["s6_plans_sha256"] = file_sha(snapshot)
    cfg["primary_headway_s"] = 900
    config_path = root / "config.yaml"
    config_path.write_text(yaml.safe_dump(config))
    monkeypatch.setattr(inputs, "DEFAULT_CONFIG", config_path)
    walking = root / "walking.json"
    walking.write_text(json.dumps({"nodes": list(stops), "links": []}))
    p["walking"] = str(walking)
    file = root / "protocol.yaml"
    file.write_text(yaml.safe_dump(p))
    return file, p
