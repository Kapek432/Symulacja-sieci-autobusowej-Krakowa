"""Pełne kursy dawców jako alternatywa budżetowa dla nowej linii."""

import itertools

import numpy as np
import pandas as pd

from krakbus.scenarios.frequency import reindex_network
from krakbus.scenarios.new_line_schedule import (
    _lineage,
    _merge_added,
    _token,
    assign_added_blocks,
)
from krakbus.sim.network import Network


def build_strengthening(
    net: Network, every: dict[str, int | None], design: dict
) -> tuple[Network, pd.DataFrame]:
    """Dodaje kopie pełnych sąsiednich kursów o tym samym wzorcu.

    Args:
        net: Oryginalny plan wszystkich linii.
        every: Linia -> k; None wyłącza dodatki, indeksy przerw 0,k,2k są wybierane.
        design: settings.window_s [s], półotwarte okno startów oryginalnych kursów.

    Returns:
        Nowa sieć i lineage; każdy dodatek startuje w połowie kwalifikowanej przerwy.

    Raises:
        ValueError: Niepoprawne k albo kolizja identyfikatora.
    """
    lo, hi = design["settings"]["window_s"]
    trips = []
    rows = []
    lineage = []
    patterns = (
        net.stop_times.sort_values(["trip_id", "stop_sequence"])
        .groupby("trip_id")
        .stop_id.agg(tuple)
    )
    for route, k in sorted(every.items()):
        if k is None:
            continue
        if not isinstance(k, int) or isinstance(k, bool) or k <= 0:
            raise ValueError("niepoprawna częstość dodatków")
        chosen = net.trips.loc[
            net.trips.route_id.astype(str).eq(route)
            & net.trips.start_s.ge(lo)
            & net.trips.start_s.lt(hi)
        ].reset_index()
        for _, group in chosen.groupby("direction_id", sort=True):
            ordered = list(group.sort_values(["start_s", "trip_id"]).itertuples())
            gaps = [
                (a, b)
                for a, b in itertools.pairwise(ordered)
                if a.start_s < b.start_s and patterns[a.trip_id] == patterns[b.trip_id]
            ]
            for a, b in gaps[::k]:
                shift = (b.start_s - a.start_s) / 2
                tid = _token(
                    net.service_date, "strengthen", route, a.trip_id, b.trip_id, shift
                )
                row = net.trips.loc[a.trip_id].to_dict()
                row.update(
                    trip_id=tid,
                    start_s=a.start_s + shift,
                    end_s=a.end_s + shift,
                    block_key=tid,
                    prev_trip=None,
                    layover_in_s=np.nan,
                    blk_idx=0,
                )
                trips.append(row)
                st = net.stop_times.loc[net.stop_times.trip_id.eq(a.trip_id)].copy()
                st["trip_id"] = tid
                st[["arr_s", "dep_s"]] += shift
                st["to_stop"] = st.stop_id.shift(-1)
                rows.extend(st.to_dict("records"))
                lineage.append(
                    {"trip_id": tid, "source_trip_id": a.trip_id, "action": "inserted"}
                )
    return _merge_added(net, trips, rows), _lineage(net, lineage)


def added_resource_hours(net: Network, added_ids: tuple[str, ...]) -> float:
    """Sumuje zajęcie dodatkowych bloków wraz z przerwami między kursami.

    Args:
        net: Sieć po przypisaniu obiegów dodatkowej floty.
        added_ids: Kursy wliczane do kosztu, bez oryginalnych obiegów.

    Returns:
        Suma końcowy przyjazd minus pierwszy odjazd bloku [pojazdogodziny].
    """
    if not added_ids:
        return 0.0
    grouped = net.trips.loc[list(added_ids)].groupby("block_key")
    return float((grouped.end_s.max() - grouped.start_s.min()).sum() / 3600)


def match_budget(
    net: Network, target_hours: float, design: dict, min_turnaround_s: float
) -> tuple[Network, pd.DataFrame, dict]:
    """Wybiera wzmocnienie najbliższe kosztowi nowej linii bez znajomości efektów.

    Args:
        net: Pełny baseline dnia.
        target_hours: Docelowe dodatkowe zajęcie [pojazdogodziny], nieujemne.
        design: donor_routes (domyślnie 139/124), siatka i tolerancja w settings.
        min_turnaround_s: Minimalny obrót dodatkowej floty [s].

    Returns:
        Wybrana sieć, lineage i rachunek z every, occupied_hours,
        target_hours, relative_mismatch i budget_matched.

    Raises:
        ValueError: Niepoprawny cel albo pusta siatka.
    """
    if not np.isfinite(target_hours) or target_hours < 0:
        raise ValueError("niepoprawny budżet")
    routes = design.get("donor_routes", ["139", "124"])
    grid = design["settings"]["strengthening_every"]
    selected = net.trips.loc[net.trips.route_id.astype(str).isin(routes)]
    donor_net = reindex_network(net, selected, net.stop_times)
    best = None
    for candidate in itertools.product(grid, repeat=len(routes)):
        every = dict(zip(routes, candidate, strict=True))
        target, lineage = build_strengthening(donor_net, every, design)
        ids = tuple(lineage.loc[lineage.action.eq("inserted"), "trip_id"])
        target = assign_added_blocks(target, ids, min_turnaround_s)
        hours = added_resource_hours(target, ids)
        distance = abs(hours - target_hours)
        if best is None or distance < best[0]:
            mismatch = (
                distance / target_hours
                if target_hours
                else (0.0 if hours == 0 else np.inf)
            )
            record = {
                "every": every,
                "occupied_hours": hours,
                "target_hours": target_hours,
                "relative_mismatch": mismatch,
                "budget_matched": bool(
                    mismatch <= design["settings"]["budget_tolerance"]
                ),
            }
            best = (distance, target, lineage, record)
    if best is None:
        raise ValueError("pusta siatka budżetu")
    _, _, _, record = best
    target, lineage = build_strengthening(net, record["every"], design)
    ids = tuple(lineage.loc[lineage.action.eq("inserted"), "trip_id"])
    target = assign_added_blocks(target, ids, min_turnaround_s)
    return target, lineage, record
