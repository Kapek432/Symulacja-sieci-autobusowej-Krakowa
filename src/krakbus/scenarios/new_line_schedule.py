"""Dodatkowe kursy i obiegi S6 bez przebudowy istniejącej oferty."""

import hashlib
from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.scenarios.frequency import reindex_network
from krakbus.scenarios.new_line_profiles import lookup_profile
from krakbus.sim.network import Network


def _token(*parts):
    return "s6-" + hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:24]


def _lineage(net, added):
    retained = pd.DataFrame(
        {
            "trip_id": net.trips.index,
            "source_trip_id": net.trips.index,
            "action": "retained",
        }
    )
    return pd.concat([retained, pd.DataFrame(added)], ignore_index=True)


def _merge_added(net, trips, rows):
    if not trips:
        return net
    added = pd.DataFrame(trips).set_index("trip_id")
    if added.index.has_duplicates or len(net.trips.index.intersection(added.index)):
        raise ValueError("kolizja identyfikatora kursu")
    st = pd.DataFrame(rows)
    pairs = list(zip(st.stop_id, st.to_stop, strict=True))
    existing = list(
        net.segments[["from_stop", "to_stop"]].itertuples(index=False, name=None)
    )
    extra = sorted({p for p in pairs if pd.notna(p[1])} - set(existing))
    segments = pd.concat(
        [net.segments, pd.DataFrame(extra, columns=["from_stop", "to_stop"])],
        ignore_index=True,
    )
    segments.index.name = net.segments.index.name
    mapping = {p: i for i, p in enumerate(existing + extra)}
    st["seg_id"] = [mapping[p] if pd.notna(p[1]) else -1 for p in pairs]
    target = replace(net, segments=segments)
    combined = pd.concat([net.trips, added])
    for column, dtype in net.trips.dtypes.items():
        if column in combined and column not in {"row_start", "n_rows"}:
            combined[column] = combined[column].astype(dtype)
    return reindex_network(
        target, combined, pd.concat([net.stop_times, st], ignore_index=True)
    )


def build_new_line(
    net: Network, profiles: pd.DataFrame, design: dict, headway_s: int
) -> tuple[Network, pd.DataFrame]:
    """Dopisuje kompletny dwukierunkowy rozkład hipotetycznej linii.

    Args:
        net: Oryginalna sieć dnia, nie jest modyfikowana.
        profiles: Profile jazdy i postoju z calib.
        design: route_id, directions ze stops/donors oraz settings.window_s [s].
        headway_s: Dodatni całkowity odstęp startów [s].

    Returns:
        Sieć z nowymi kursami i lineage trip_id/source_trip_id/action.
        Nowe kursy początkowo mają osobne bloki; oryginalne seg_id są zachowane.

    Raises:
        ValueError: Brak profilu, kolizja ID albo niepoprawny plan.
    """
    if not isinstance(headway_s, int) or headway_s <= 0:
        raise ValueError("niepoprawny odstęp")
    lo, hi = design["settings"]["window_s"]
    if hi <= lo:
        raise ValueError("niepoprawne okno")
    trips, rows, lineage = [], [], []
    for direction, item in sorted(design["directions"].items()):
        stops, donors = item["stops"], item["donors"]
        if len(stops) < 2 or len(donors) != len(stops) - 1:
            raise ValueError("niezgodny przebieg")
        for start in range(lo, hi, headway_s):
            tid = _token(net.service_date, design["route_id"], direction, start)
            now = float(start)
            for j, stop in enumerate(stops):
                arrival = now
                flag = "terminal"
                if j < len(donors):
                    donor, dest = donors[j], stops[j + 1]
                    _, dwell, dwell_flag = lookup_profile(
                        profiles, donor, stop, dest, arrival
                    )
                    departure = arrival + (dwell if j else 0)
                    travel, _, travel_flag = lookup_profile(
                        profiles, donor, stop, dest, departure
                    )
                    flag = dwell_flag + "|" + travel_flag
                    now = departure + travel
                else:
                    departure, travel, dest = arrival, 0, None
                rows.append(
                    {
                        "trip_id": tid,
                        "stop_sequence": j,
                        "stop_id": stop,
                        "arr_s": arrival,
                        "dep_s": departure,
                        "t_s": travel,
                        "to_stop": dest,
                        "profile_flag": flag,
                    }
                )
            trips.append(
                {
                    "trip_id": tid,
                    "route_id": design["route_id"],
                    "direction_id": str(direction),
                    "start_s": float(start),
                    "end_s": now,
                    "block_key": tid,
                    "blk_idx": 0,
                    "prev_trip": None,
                    "layover_in_s": np.nan,
                }
            )
            lineage.append(
                {"trip_id": tid, "source_trip_id": None, "action": "inserted"}
            )
    return _merge_added(net, trips, rows), _lineage(net, lineage)


def assign_added_blocks(
    net: Network, added_ids: tuple[str, ...], min_turnaround_s: float
) -> Network:
    """Łączy wyłącznie dodatki w zachłanne obiegi na zgodnych słupkach.

    Args:
        net: Sieć z dodatkowymi kursami.
        added_ids: Kursy osobnej floty; oryginalne kursy nie zmieniają bloków.
        min_turnaround_s: Wymagany nieujemny obrót [s], uwzględniający minimum modelu.

    Returns:
        Sieć z nowymi block_key/prev_trip/layover_in_s/blk_idx tylko dodatków.

    Raises:
        ValueError: Nieskończone minimum, brak kursu lub kolizja bloku.
    """
    if not np.isfinite(min_turnaround_s) or min_turnaround_s < 0:
        raise ValueError("niepoprawny obrót")
    if not added_ids:
        return net
    trips = net.trips.copy(deep=True)
    st = (
        net.stop_times.sort_values(["trip_id", "stop_sequence"])
        .groupby("trip_id")
        .stop_id
    )
    starts, ends = st.first(), st.last()
    states = []
    for tid, row in (
        trips.loc[list(added_ids)]
        .reset_index()
        .sort_values(["start_s", "trip_id"])
        .set_index("trip_id")
        .iterrows()
    ):
        eligible = [
            x
            for x in states
            if x["stop"] == starts[tid] and x["end"] + min_turnaround_s <= row.start_s
        ]
        if eligible:
            state = min(eligible, key=lambda x: (-x["end"], x["block"]))
            prev = state["trip"]
            gap = row.start_s - state["end"]
            idx = state["idx"] + 1
        else:
            block = "s6-block-" + _token(tid)
            if block in set(net.trips.loc[~net.trips.index.isin(added_ids)].block_key):
                raise ValueError("kolizja bloku")
            state = {"block": block}
            states.append(state)
            prev = None
            gap = np.nan
            idx = 0
        trips.loc[tid, ["block_key", "prev_trip", "layover_in_s", "blk_idx"]] = [
            state["block"],
            prev,
            gap,
            idx,
        ]
        state.update(stop=ends[tid], end=row.end_s, trip=tid, idx=idx)
    return reindex_network(net, trips, net.stop_times)
