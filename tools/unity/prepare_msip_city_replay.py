"""Wybiera pełną flotę DES 07:30-08:00 do lokalnego pokazu MSIP miasta."""

import argparse
import hashlib
import json
import logging
import shutil
from pathlib import Path

LOG = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/m6_city/city-m6-replay.jsonl"),
    )
    parser.add_argument(
        "--network",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/m6_city/network.json"),
    )
    parser.add_argument(
        "--out", type=Path, default=Path("unity/Assets/StreamingAssets/data/msip_city")
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    rows = []
    for line in args.source.open():
        row = json.loads(line)
        if 27000 <= row.get("sim_time_s", -1) <= 28800:
            rows.append(row)
    if not rows:
        raise ValueError("Brak danych w oknie 07:30-08:00")
    rows.sort(key=lambda r: (r["t"], r["vehicle_id"]))
    payload = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows).encode()
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "replay.jsonl").write_bytes(payload)
    source_meta = json.loads(args.source.with_suffix(".meta.json").read_text())
    meta = {
        key: source_meta[key]
        for key in (
            "schema_version",
            "source",
            "run_id",
            "seed",
            "service_date",
            "gtfs",
            "origin",
            "model_variant",
            "min_travel_s",
            "scenario_pair_id",
            "scenario_name",
        )
        if key in source_meta
    }
    with args.source.open("rb") as stream:
        source_sha = hashlib.file_digest(stream, "sha256").hexdigest()
    offset = rows[0]["sim_time_s"] - rows[0]["t"]
    meta.update(
        source_file=str(args.source),
        source_sha256=source_sha,
        sha256=hashlib.sha256(payload).hexdigest(),
        network_sha256=hashlib.sha256(args.network.read_bytes()).hexdigest(),
        t_min=min(r["t"] for r in rows),
        t_max=max(r["t"] for r in rows),
        local_offset_s=offset,
        start_t=27329 - offset,
        rows=len(rows),
        tracks=len({r["vehicle_id"] for r in rows}),
        routes=sorted({r["route_id"] for r in rows}),
    )
    (args.out / "replay.meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n"
    )
    shutil.copyfile(args.network, args.out / "network.json")
    LOG.info(
        "Pełna flota: %s wierszy, %s trajektorii, %s linii",
        len(rows),
        meta["tracks"],
        len(meta["routes"]),
    )


if __name__ == "__main__":
    main()
