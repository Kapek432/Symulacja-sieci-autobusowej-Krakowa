import numpy as np
import pandas as pd

from krakbus.sim.network import Network


def operational_net(
    starts=(18000, 18600), offsets=(0, 60, 120), dwell=0.0, blocks=None, stops=None
):
    stops = stops or [f"s{i}" for i in range(len(offsets))]
    blocks = blocks or [f"b{i}" for i in range(len(starts))]
    trips, rows = [], []
    for i, start in enumerate(starts):
        tid = f"T{i}"
        arr = np.array(offsets, dtype=float) + start
        post = np.zeros(len(arr))
        post[1:-1] = dwell
        dep = arr + post
        trips.append(
            {
                "trip_id": tid,
                "route_id": "A",
                "direction_id": "0",
                "block_key": blocks[i],
                "start_s": dep[0],
                "end_s": arr[-1],
                "row_start": len(rows),
                "n_rows": len(arr),
            }
        )
        for k in range(len(arr)):
            rows.append(
                {
                    "trip_id": tid,
                    "stop_sequence": k + 1,
                    "stop_id": stops[k],
                    "arr_s": arr[k],
                    "dep_s": dep[k],
                    "t_s": arr[k + 1] - dep[k] if k + 1 < len(arr) else 0.0,
                    "seg_id": k if k + 1 < len(arr) else -1,
                }
            )
    tr = pd.DataFrame(trips).sort_values(["block_key", "start_s", "trip_id"])
    tr["blk_idx"] = tr.groupby("block_key").cumcount()
    tr["prev_trip"] = tr.groupby("block_key").trip_id.shift()
    tr["layover_in_s"] = tr.start_s - tr.groupby("block_key").end_s.shift()
    seg = pd.DataFrame({"from_stop": stops[:-1], "to_stop": stops[1:]}).rename_axis(
        "seg_id"
    )
    return Network("2026-10-14", 0.0, tr.set_index("trip_id"), pd.DataFrame(rows), seg)
