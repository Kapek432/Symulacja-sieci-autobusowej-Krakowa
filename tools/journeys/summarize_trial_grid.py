"""Zweryfikuj dziewięć partycji i zapisz sparowane metryki próbnego grafu S83."""

import argparse
import json
from pathlib import Path

import pandas as pd
import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.inputs import VARIANTS, file_sha, query_departure
from krakbus.journeys.report import summarize


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--headway-s", type=int, choices=(600, 900, 1200), default=900)
    args = parser.parse_args()
    config = yaml.safe_load(DEFAULT_CONFIG.read_text())["journeys"]
    clocks = set(range(*config["window_s"], config["step_s"]))
    prefix = "grid" if args.headway_s == 900 else f"grid-headway-{args.headway_s}"
    files = {}
    rows = []
    for day in config["expected_days"]:
        identity = None
        for variant in VARIANTS:
            stem = "grid" if variant == "baseline" else prefix
            path = args.input / f"{stem}-{day}-{variant}.json"
            files[path.name] = file_sha(path)
            raw = json.loads(path.read_text())
            graph = (
                raw["audit_sha256"],
                raw["candidates_sha256"],
                raw.get("max_offset_m", 5),
                raw["attachments"],
                raw["studio_access"],
                raw["dworzec_access"],
                raw.get("tram_platform_edges"),
                raw.get("politechnika_platform"),
                raw.get("platform_exits"),
                raw.get("bus_anchors_sha256"),
                raw.get("platform_anchors_sha256"),
            )
            if identity is None:
                identity = graph
            if (
                raw["purpose"] != "exploratory_grid"
                or raw["routing_ready"]
                or raw["day"] != day
                or graph != identity
                or len(raw["rows"]) != 6 * len(clocks)
            ):
                raise ValueError(f"Niespójna partycja siatki: {path}")
            for row in raw["rows"]:
                journey = row["journey"]
                clock = row["departure_clock_s"]
                if (
                    row["variant"] != variant
                    or clock not in clocks
                    or journey["departure_s"] != query_departure(day, clock)
                ):
                    raise ValueError(f"Niespójny wiersz siatki: {path}")
                relation = f"{row['relation']}:{row['origin']}"
                found = journey["status"] == "found"
                rows.append(
                    {
                        "query_id": f"{day}:{relation}:{clock}",
                        "day": day,
                        "variant": variant,
                        "relation_id": relation,
                        "role": "main" if row["relation"] == "studio" else "control",
                        "status": journey["status"],
                        **{
                            key: row[key] if found else None
                            for key in ("total_s", "walk_s", "wait_s", "ride_s")
                        },
                        "transfers": max(
                            0, sum(leg["kind"] == "ride" for leg in journey["legs"]) - 1
                        )
                        if found
                        else None,
                    }
                )
    report = summarize(pd.DataFrame(rows))
    csv_path = args.input / f"{prefix}-summary.csv"
    manifest_path = csv_path.with_suffix(".json")
    if csv_path.exists() or manifest_path.exists():
        raise FileExistsError(f"Podsumowanie już istnieje: {csv_path}")
    report.to_csv(csv_path, index=False)
    with manifest_path.open("x") as stream:
        json.dump(
            {
                "purpose": "exploratory_grid",
                "routing_ready": False,
                "headway_s": args.headway_s,
                "queries_per_variant": len(rows) // len(VARIANTS),
                "partitions": files,
                "summary_sha256": file_sha(csv_path),
            },
            stream,
            indent=2,
        )


if __name__ == "__main__":
    main()
