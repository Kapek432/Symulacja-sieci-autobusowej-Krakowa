"""Sparowane zapytania planowe i integralne wznowienie partycji wynikowych."""

import json
import logging
from dataclasses import asdict
from pathlib import Path

import pandas as pd

from krakbus.journeys.codec import read_timetable, read_walking
from krakbus.journeys.inputs import VARIANTS, file_sha, query_departure, validate_inputs
from krakbus.journeys.models import Limits
from krakbus.journeys.router import JourneyRouter

LOG = logging.getLogger(__name__)


def query_grid(protocol: dict) -> list[dict]:
    """Tworzy identyczną siatkę chwil rozpoczęcia dla wszystkich wariantów.

    Args:
        protocol: Sprawdzony protokół z days, relations, window_s i step_s.

    Returns:
        Uporządkowane zapytania z query_id, lokalnym clock_s i departure_s UTC.
    """
    lo, hi = protocol["window_s"]
    return [
        {
            **relation,
            "day": day,
            "clock_s": clock,
            "departure_s": query_departure(day, clock),
            "query_id": f"{day}:{relation['id']}:{clock}",
        }
        for day in protocol["days"]
        for relation in protocol["relations"]
        for clock in range(lo, hi, protocol["step_s"])
    ]


def run_comparison(inputs: Path, output: Path, resume: bool = False) -> dict:
    """Uruchamia identyczne zapytania we wszystkich zamrożonych wariantach.

    Args:
        inputs: Katalog poprawnego zamrożenia; pełne i smoke są jawnie rozróżnione.
        output: Nowy katalog wyników albo ten sam przy jawnym wznowieniu.
        resume: Zachowuje zgodne partycje wraz z czasami modyfikacji.

    Returns:
        Manifest z tożsamością, budżetem i SHA każdej partycji Parquet.

    Raises:
        ValueError: Niezgodne wejścia, wynik, uszkodzona partycja lub brak resume.
    """
    frozen = validate_inputs(inputs)
    protocol = frozen["protocol"]
    output = Path(output)
    file = output / "run.json"
    if output.exists() and any(output.iterdir()) and not resume:
        raise ValueError("Istniejące wyniki wymagają jawnego resume")
    if file.exists():
        result = json.loads(file.read_text())
        if result["fingerprint"] != frozen["fingerprint"]:
            raise ValueError("Wyniki pochodzą z innych wejść")
    else:
        result = {
            "schema": "s83-run-v1",
            "protocol": protocol,
            "input_manifest": frozen,
            "mode": protocol["mode"],
            "fingerprint": frozen["fingerprint"],
            "budgets": frozen["budgets"],
            "partitions": {},
        }
    output.mkdir(parents=True, exist_ok=True)
    limits = Limits(**protocol["limits"])
    walking_paths = protocol["walking"]
    queries = query_grid(protocol)
    for day in protocol["days"]:
        walking_path = (
            walking_paths[day] if isinstance(walking_paths, dict) else walking_paths
        )
        walking = read_walking(Path(walking_path))
        for variant in VARIANTS:
            key = f"{day}-{variant}"
            if key in result["partitions"]:
                record = result["partitions"][key]
                existing = output / record["file"]
                if not existing.is_file() or file_sha(existing) != record["sha256"]:
                    raise ValueError("Uszkodzona partycja wyniku")
                continue
            name = key + ".parquet"
            target = output / name
            if target.exists():
                raise ValueError("Partycja bez zgodnego wpisu manifestu")
            table, _ = read_timetable(Path(protocol["datasets"][day][variant]))
            router = JourneyRouter(table, walking)
            rows = []
            for relation in queries:
                if relation["day"] != day:
                    continue
                depart = relation["departure_s"]
                j = router.find(
                    protocol["points"][relation["origin"]]["node"],
                    protocol["points"][relation["destination"]]["node"],
                    depart,
                    limits,
                )
                rows.append(
                    {
                        "query_id": relation["query_id"],
                        "day": day,
                        "relation_id": relation["id"],
                        "role": relation["role"],
                        "variant": variant,
                        "mode": protocol["mode"],
                        "departure_s": depart,
                        "arrival_s": j.arrival_s,
                        "status": j.status,
                        "total_s": j.total_s,
                        "walk_s": j.walk_s if j.arrival_s is not None else None,
                        "wait_s": j.wait_s if j.arrival_s is not None else None,
                        "ride_s": j.ride_s if j.arrival_s is not None else None,
                        "walk_m": j.walk_m if j.arrival_s is not None else None,
                        "transfers": j.transfers if j.arrival_s is not None else None,
                        "legs_json": json.dumps(
                            [asdict(v) for v in j.legs], ensure_ascii=False
                        ),
                    }
                )
            validate_inputs(inputs)
            frame = pd.DataFrame(rows)
            if frame.query_id.duplicated().any():
                raise ValueError("Powtórzone zapytanie")
            found = frame.loc[frame.status.eq("found")]
            if not (
                (found.walk_s + found.wait_s + found.ride_s - found.total_s).abs()
                < 1e-6
            ).all():
                raise ValueError("Niezgodna suma składników czasu")
            temporary = target.with_suffix(".tmp")
            frame.to_parquet(temporary, index=False)
            temporary.replace(target)
            result["partitions"][key] = {
                "file": name,
                "sha256": file_sha(target),
                "rows": len(frame),
            }
            temporary = file.with_suffix(".tmp")
            temporary.write_text(
                json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
            )
            temporary.replace(file)
            LOG.info("S83 %s: %s zapytań", key, len(frame))
    return result
