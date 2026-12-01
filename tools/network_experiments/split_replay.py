"""Dzieli replay na cztery okna, zachowując próbki potrzebne do interpolacji."""

import json
import sys
from contextlib import ExitStack
from pathlib import Path

from krakbus.calib.snapshot import sha256

root = Path(sys.argv[1]).resolve() / "replay-v1"
source = root / "city-m6-replay.jsonl"
meta = json.loads((root / "city-m6-replay.meta.json").read_text())
assert sha256(source) == meta["sha256"]
bounds = [meta["t_min"] + (meta["t_max"] - meta["t_min"]) * i / 4 for i in range(5)]
parts = root / "windows"
parts.mkdir(exist_ok=True)
records = [
    {
        "rows": 0,
        "primary_rows": 0,
        "t_min": float("inf"),
        "t_max": float("-inf"),
        "vehicles": set(),
        "trips": set(),
        "routes": set(),
    }
    for _ in range(4)
]
with ExitStack() as stack:
    stream = stack.enter_context(source.open("rb"))
    paths = [parts / f"city-m6-part-{i + 1}.jsonl" for i in range(4)]
    outputs = [stack.enter_context(p.open("wb")) for p in paths]

    def _write(i, line, row, *, primary):
        outputs[i].write(line)
        stats = records[i]
        stats["rows"] += 1
        stats["primary_rows"] += primary
        stats["t_min"] = min(stats["t_min"], row["t"])
        stats["t_max"] = max(stats["t_max"], row["t"])
        for key in ["vehicle", "trip", "route"]:
            stats[key + "s"].add(row[key + "_id"])

    prior = None
    for line in stream:
        row = json.loads(line)
        i = sum(row["t"] >= edge for edge in bounds[1:-1])
        if prior is not None:
            old_i, old_line, old = prior
            if old["vehicle_id"] == row["vehicle_id"]:
                assert old["t"] < row["t"]
                if old_i != i and row["t"] - old["t"] <= 120:
                    assert i == old_i + 1
                    _write(old_i, line, row, primary=False)
                    _write(i, old_line, old, primary=False)
        _write(i, line, row, primary=True)
        prior = i, line, row

assert sum(r["primary_rows"] for r in records) == meta["rows"]
assert set.union(*(r["routes"] for r in records)) == set(meta["routes"])
assert len(set.union(*(r["trips"] for r in records))) == meta["accepted_trips"]
manifest = []
for i, (path, stats) in enumerate(zip(paths, records, strict=True)):
    header = {
        k: v
        for k, v in meta.items()
        if k not in {"diagnostics", "visible_routes", "routes_without_visible_samples"}
    }
    header.update(stats)
    header.update(
        run_id=f"{meta['run_id']}_part_{i + 1}",
        routes=sorted(stats["routes"]),
        trips=len(stats["trips"]),
        vehicles=len(stats["vehicles"]),
        nominal_t_min=bounds[i],
        nominal_t_max=bounds[i + 1],
        data_file=path.name,
        sha256=sha256(path),
        full_replay_sha256=meta["sha256"],
    )
    header.pop("input_trips", None)
    header.pop("accepted_trips", None)
    path.with_suffix(".meta.json").write_text(json.dumps(header, indent=2) + "\n")
    manifest.append(
        {
            "file": path.name,
            "bytes": path.stat().st_size,
            "sha256": header["sha256"],
            "rows": header["rows"],
            "primary_rows": header["primary_rows"],
            "vehicles": header["vehicles"],
            "nominal_t_min": bounds[i],
            "nominal_t_max": bounds[i + 1],
        }
    )
(parts / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
print(json.dumps(manifest, indent=2))
