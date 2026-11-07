import json
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path

import pytest
import yaml

from krakbus.journeys.gtfs import load_feed
from krakbus.journeys.inputs import freeze_inputs, validate_inputs
from krakbus.journeys.models import StopTime, Trip
from krakbus.journeys.walking import load_limits
from tests.journeys.test_gtfs import feed


def protocol(tmp_path):
    raw = feed(tmp_path)
    begin = datetime(2026, 10, 8, 4, tzinfo=UTC)
    end = datetime(2026, 10, 8, 8, tzinfo=UTC)
    tables = [load_feed(raw, ns, begin, end) for ns in ["A", "M", "T"]]
    stops = {k: asdict(v) for t in tables for k, v in t.stops.items()}
    base = [asdict(t) for table in tables for t in table.trips]
    epoch = datetime(2026, 10, 8, 5, tzinfo=UTC).timestamp()
    added = asdict(
        Trip(
            "A:new",
            "A:S6",
            date(2026, 10, 8),
            (
                StopTime("A:a", epoch + 30, epoch + 30),
                StopTime("A:b", epoch + 60, epoch + 60),
            ),
        )
    )
    datasets = {}
    for variant, extras in [
        ("baseline", []),
        ("new_line", [added]),
        ("strengthening", [{**added, "trip_id": "A:strength"}]),
    ]:
        path = tmp_path / f"{variant}.json"
        path.write_text(
            json.dumps(
                {
                    "trips": base + extras,
                    "stops": stops,
                    "transfer_rules": [],
                    "blocks": {e["trip_id"]: [e["trip_id"]] for e in extras},
                },
                default=str,
            )
        )
        datasets[variant] = str(path)
    walk = tmp_path / "walking.json"
    walk.write_text(json.dumps({"nodes": list(stops), "links": []}))
    p = {
        "schema": "s83-inputs-v1",
        "mode": "smoke",
        "days": ["2026-10-08"],
        "limits": asdict(load_limits()),
        "points": {
            "campus": {"node": "A:a", "lat": 50, "lon": 20},
            "arena": {"node": "A:b", "lat": 50.01, "lon": 20},
        },
        "relations": [
            {"id": "main", "origin": "campus", "destination": "arena", "role": "main"}
        ],
        "window_s": [25200, 25500],
        "step_s": 300,
        "walking": str(walk),
        "audits": {
            "points": True,
            "walking": True,
            "overlap": True,
            "historical": True,
        },
        "datasets": {"2026-10-08": datasets},
        "sources": {"2026-10-08": {ns: str(raw) for ns in ["A", "M", "T"]}},
        "allow_driver_request": False,
    }
    file = tmp_path / "protocol.yaml"
    file.write_text(yaml.safe_dump(p))
    return file, p


def save(file, p):
    file.write_text(yaml.safe_dump(p))


def test_complete_smoke_freezes_and_detects_source_changes(tmp_path):
    file, p = protocol(tmp_path)
    out = tmp_path / "frozen"
    f = freeze_inputs(file, out)
    assert validate_inputs(out)["fingerprint"] == f["fingerprint"]
    Path(p["sources"]["2026-10-08"]["M"]).write_bytes(b"changed")
    with pytest.raises(ValueError):
        validate_inputs(out)


@pytest.mark.parametrize(
    "problem",
    [
        "missing_M",
        "missing_T",
        "missing_day",
        "unaudited",
        "missing_graph_node",
        "changed_original",
    ],
)
def test_incomplete_or_inconsistent_inputs_fail(tmp_path, problem):
    file, p = protocol(tmp_path)
    if problem.startswith("missing_") and problem[-1] in ["M", "T"]:
        p["sources"]["2026-10-08"].pop(problem[-1])
    elif problem == "missing_day":
        p["mode"] = "full"
    elif problem == "unaudited":
        p["audits"]["walking"] = False
    elif problem == "missing_graph_node":
        path = Path(p["walking"])
        d = json.loads(path.read_text())
        d["nodes"].remove("M:a")
        path.write_text(json.dumps(d))
    elif problem == "changed_original":
        path = Path(p["datasets"]["2026-10-08"]["new_line"])
        d = json.loads(path.read_text())
        d["trips"][0]["stops"][0]["departure_s"] += 1
        path.write_text(json.dumps(d))
    save(file, p)
    with pytest.raises(ValueError):
        freeze_inputs(file, tmp_path / "frozen")


def test_changed_buffer_has_distinct_identity(tmp_path):
    file, p = protocol(tmp_path)
    a = freeze_inputs(file, tmp_path / "one")
    p["limits"]["transfer_buffer_s"] = 61
    save(file, p)
    b = freeze_inputs(file, tmp_path / "two")
    assert a["fingerprint"] != b["fingerprint"]


def test_unregistered_offer_and_changed_source_stop_fail(tmp_path):
    for issue in ["unknown_offer", "changed_stop"]:
        case = tmp_path / issue
        case.mkdir()
        file, p = protocol(case)
        for name in ["baseline", "new_line", "strengthening"]:
            path = Path(p["datasets"]["2026-10-08"][name])
            data = json.loads(path.read_text())
            if issue == "unknown_offer":
                data["trips"].append({**data["trips"][0], "trip_id": "X:hidden"})
            else:
                data["stops"]["M:a"]["lat"] = 51
            path.write_text(json.dumps(data))
        with pytest.raises(ValueError):
            freeze_inputs(file, case / "freeze")


def test_query_clock_is_local_even_on_dst_day():
    from krakbus.journeys.inputs import query_departure

    assert (
        query_departure("2026-10-25", 25200)
        == datetime(2026, 10, 25, 6, tzinfo=UTC).timestamp()
    )


def test_source_plan_route_cannot_change(tmp_path):
    from dataclasses import replace

    import pandas as pd

    from krakbus.journeys.inputs import _verify_plans

    _file, p = protocol(tmp_path)
    from krakbus.journeys.codec import read_timetable

    table, _ = read_timetable(Path(p["datasets"]["2026-10-08"]["baseline"]))
    table = replace(
        table, trips=tuple(t for t in table.trips if t.trip_id.startswith("A:"))
    )
    trips = tmp_path / "trips.parquet"
    stops = tmp_path / "stops.parquet"
    pd.DataFrame(
        [
            {
                "trip_id": "t",
                "route_id": "r",
                "start_s": 111600,
                "end_s": 112200,
                "block_key": "block",
            }
        ]
    ).to_parquet(trips)
    pd.DataFrame(
        [
            {
                "trip_id": "t",
                "stop_id": "a",
                "stop_sequence": 2,
                "arr_s": 111600,
                "dep_s": 111600,
            },
            {
                "trip_id": "t",
                "stop_id": "b",
                "stop_sequence": 10,
                "arr_s": 112200,
                "dep_s": 112200,
            },
        ]
    ).to_parquet(stops)
    _verify_plans(table, {"trips": trips, "stops": stops}, "2026-10-07")
    changed = replace(table, trips=(replace(table.trips[0], route_id="A:wrong"),))
    with pytest.raises(ValueError):
        _verify_plans(changed, {"trips": trips, "stops": stops}, "2026-10-07")


def test_review_plan_provenance_rejects_consistent_but_changed_parquet(
    tmp_path, monkeypatch
):
    import pandas as pd

    from tests.journeys.full_fixture import full_protocol

    file, p = full_protocol(tmp_path, monkeypatch)
    for variant in ["baseline", "new_line", "strengthening"]:
        path = Path(p["datasets"]["2026-10-06"][variant])
        data = json.loads(path.read_text())
        for trip in data["trips"]:
            if trip["trip_id"] == "A:t":
                for stop in trip["stops"]:
                    stop["arrival_s"] += 60
                    stop["departure_s"] += 60
        path.write_text(json.dumps(data))
        for kind in ["trips", "stops"]:
            path = Path(p["plan_sources"]["2026-10-06"][variant][kind])
            frame = pd.read_parquet(path)
            mask = frame.trip_id.eq("t")
            for column in (
                ["start_s", "end_s"] if kind == "trips" else ["arr_s", "dep_s"]
            ):
                frame.loc[mask, column] += 60
            frame.to_parquet(path, index=False)
    with pytest.raises(ValueError):
        freeze_inputs(file, tmp_path / "freeze")


def test_review_original_A_and_donor_flags_cannot_be_enabled(tmp_path, monkeypatch):
    from tests.journeys.full_fixture import full_protocol

    file, p = full_protocol(tmp_path, monkeypatch)
    for variant in ["baseline", "new_line", "strengthening"]:
        path = Path(p["datasets"]["2026-10-06"][variant])
        data = json.loads(path.read_text())
        for trip in data["trips"]:
            if trip["trip_id"] == "A:t":
                for stop in trip["stops"]:
                    stop["pickup"] = True
                    stop["dropoff"] = True
        path.write_text(json.dumps(data))
    save(file, p)
    with pytest.raises(ValueError):
        freeze_inputs(file, tmp_path / "freeze")


def test_review_source_transfer_prohibition_cannot_disappear(tmp_path):
    import zipfile

    file, p = protocol(tmp_path)
    source = Path(p["sources"]["2026-10-08"]["T"])
    with zipfile.ZipFile(source, "a") as z:
        z.writestr("transfers.txt", "from_stop_id,to_stop_id,transfer_type\na,b,3\n")
    with pytest.raises(ValueError):
        freeze_inputs(file, tmp_path / "freeze")


def test_review_valid_full_contract_remains_accepted(tmp_path, monkeypatch):
    from tests.journeys.full_fixture import full_protocol

    file, _ = full_protocol(tmp_path, monkeypatch)
    result = freeze_inputs(file, tmp_path / "freeze")
    assert result["protocol"]["mode"] == "full"
    assert len(result["budgets"]) == 3


@pytest.mark.parametrize("variant", ["new_line", "strengthening"])
def test_review_added_trip_flags_cannot_be_enabled(tmp_path, monkeypatch, variant):
    from tests.journeys.full_fixture import full_protocol

    file, p = full_protocol(tmp_path, monkeypatch)
    path = Path(p["datasets"]["2026-10-06"][variant])
    data = json.loads(path.read_text())
    for trip in data["trips"]:
        if trip["trip_id"].startswith("A:extra"):
            for stop in trip["stops"]:
                stop["pickup"] = True
                stop["dropoff"] = True
    path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="dawcy|polityką"):
        freeze_inputs(file, tmp_path / "freeze")


def test_extra_stop_requires_explicit_hypothetical_source(tmp_path, monkeypatch):
    import zipfile

    from tests.journeys.full_fixture import full_protocol

    file, p = full_protocol(tmp_path, monkeypatch)
    extra = {
        "stop_id": "A:historical",
        "name": "Historyczny",
        "lat": 50.02,
        "lon": 20,
        "code": "461-82",
        "parent_station": "",
    }
    for variants in p["datasets"].values():
        for value in variants.values():
            path = Path(value)
            data = json.loads(path.read_text())
            data["stops"][extra["stop_id"]] = extra
            path.write_text(json.dumps(data))
    walking_path = Path(p["walking"])
    walking = json.loads(walking_path.read_text())
    walking["nodes"].append(extra["stop_id"])
    walking_path.write_text(json.dumps(walking))
    with pytest.raises(ValueError, match="Słupki|definicj"):
        freeze_inputs(file, tmp_path / "undeclared")
    auxiliary = tmp_path / "definitions.zip"
    with zipfile.ZipFile(auxiliary, "w") as z:
        z.writestr(
            "stops.txt",
            "stop_id,stop_name,stop_lat,stop_lon,stop_code\nhistorical,Historyczny,50.02,20,461-82\n",
        )
    from krakbus.journeys.inputs import file_sha

    p["additional_stop_sources"] = [
        {
            "path": str(auxiliary),
            "sha256": file_sha(auxiliary),
            "namespace": "A",
            "stop_ids": ["historical"],
            "purpose": "hypothetical_definition",
        }
    ]
    save(file, p)
    result = freeze_inputs(file, tmp_path / "declared")
    assert (
        result["protocol"]["additional_stop_sources"][0]["purpose"]
        == "hypothetical_definition"
    )


def test_full_mode_rejects_trial_graph(tmp_path, monkeypatch):
    from tests.journeys.full_fixture import full_protocol

    file, config = full_protocol(tmp_path, monkeypatch)
    path = Path(config["walking"])
    graph = json.loads(path.read_text())
    graph["routing_ready"] = False
    path.write_text(json.dumps(graph))
    with pytest.raises(ValueError, match="Graf próbny"):
        freeze_inputs(file, tmp_path / "freeze")
