"""Wybiera fragment istniejącego replayu z największą obsadą próbki MSIP."""

import argparse
import hashlib
import json
import logging
from collections import defaultdict
from pathlib import Path

import numpy as np

LOG = logging.getLogger(__name__)


def main():
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/obs_peak30.jsonl"),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=Path("unity/Assets/StreamingAssets/data/msip_bus_demo"),
    )
    parser.add_argument("--local-from", type=float, default=27000)
    parser.add_argument("--local-to", type=float, default=28800)
    args = parser.parse_args()
    source, dest = args.source, args.out
    dest.mkdir(exist_ok=True)
    rect = (-1038, -238, -862, -72)
    groups = defaultdict(list)
    for line in source.open():
        row = json.loads(line)
        if not args.local_from <= row["sim_time_s"] <= args.local_to:
            continue
        groups[row["vehicle_id"]].append(row)
    selected = {}
    for vehicle, rows in groups.items():
        rows.sort(key=lambda r: r["t"])
        if any(
            rect[0] <= r["x"] <= rect[2] and rect[1] <= r["z"] <= rect[3] for r in rows
        ):
            selected[vehicle] = rows
    tmin = min(r["t"] for rows in selected.values() for r in rows)
    tmax = max(r["t"] for rows in selected.values() for r in rows)
    times = np.arange(tmin, tmax + 1, 1.0)
    counts = np.zeros(len(times), dtype=int)
    for rows in selected.values():
        t = np.array([r["t"] for r in rows], dtype=float)
        x = np.interp(times, t, [r["x"] for r in rows])
        z = np.interp(times, t, [r["z"] for r in rows])
        i = np.clip(np.searchsorted(t, times, side="right") - 1, 0, len(t) - 1)
        gap = t[np.minimum(i + 1, len(t) - 1)] - t[i]
        valid = (times >= t[0]) & (times <= t[-1]) & (gap <= 120)
        valid &= np.array([r.get("visible", True) for r in rows])[i]
        counts += (
            valid & (x >= rect[0]) & (x <= rect[2]) & (z >= rect[1]) & (z <= rect[3])
        )
    peak = float(times[np.argmax(counts)])
    lo, hi = max(tmin, peak - 75), min(tmax, peak + 165)
    # Jeden punkt przed i po oknie zachowuje interpolację na jego granicach.
    output = []
    for rows in selected.values():
        included = [i for i, row in enumerate(rows) if lo <= row["t"] <= hi]
        if included:
            output.extend(
                rows[max(0, included[0] - 1) : min(len(rows), included[-1] + 2)]
            )
    output.sort(key=lambda r: (r["t"], r["vehicle_id"]))
    path = dest / "obs_local.jsonl"
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in output))
    with source.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    metadata = {
        "source": str(source),
        "source_sha256": digest,
        "export_sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "service_date": output[0]["service_date"],
        "source_kind": output[0]["source"],
        "kind": "original replay timestamps, positions and bearings",
        "local_window_s": [args.local_from, args.local_to],
        "t_min": lo,
        "t_max": hi,
        "start_t": peak,
        "local_offset_s": output[0]["sim_time_s"] - output[0]["t"],
        "peak_in_view": int(counts.max()),
        "bus_center_rect": rect,
        "vehicles": len({r["vehicle_id"] for r in output}),
        "rows": len(output),
    }
    (dest / "demo.json").write_text(
        json.dumps(metadata, indent=2, ensure_ascii=False) + "\n"
    )
    LOG.info(
        "%s: %s pojazdów, %s w kadrze w wybranej chwili; %s wierszy",
        metadata["source_kind"],
        metadata["vehicles"],
        metadata["peak_in_view"],
        len(output),
    )


if __name__ == "__main__":
    main()
