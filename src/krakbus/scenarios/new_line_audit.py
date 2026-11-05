"""Kontrole fizycznej chronologii i planowe zasoby dodatkowej floty."""

import numpy as np

from krakbus.scenarios.new_line_budget import added_resource_hours
from krakbus.sim.network import Network
from krakbus.sim.params import ModelParams


def audit_trajectory(net: Network, delays: np.ndarray, model: ModelParams) -> dict:
    """Sprawdza czasy realizacji i obrót każdego pojazdu.

    Args:
        net: Pełny plan realizacji.
        delays: Opóźnienia przyjazdu/odjazdu [s] w kolejności stop_times.
        model: Chronologiczny model z minimami jazdy i obrotu.

    Returns:
        Minimum jazdy [s], udział aktywnego minimum i liczebności naruszeń.

    Raises:
        ValueError: Nieskończony wynik albo naruszenie chronologii powyżej 1e-6 s.
    """
    if len(delays) != len(net.stop_times) or not np.isfinite(delays).all():
        raise ValueError("chronologia: niekompletna realizacja")
    st = net.stop_times
    trips = net.trips
    arr = st.arr_s.to_numpy(float) + delays
    dep = st.dep_s.to_numpy(float) + delays
    outgoing = st.seg_id.to_numpy() >= 0
    positions = np.flatnonzero(outgoing)
    travel = arr[positions + 1] - dep[positions]
    violations = int((travel < model.min_travel_s - 1e-6).sum())
    first = trips.row_start.to_numpy(int)
    last = first + trips.n_rows.to_numpy(int) - 1
    prev = trips.index.get_indexer(trips.prev_trip)
    has = prev >= 0
    minima = np.array(
        [model.routes.get(str(r), model).loop.l_min_s for r in trips.route_id]
    )
    # Postój początkowy jest częścią obrotu: minimum ogranicza odjazd,
    # natomiast pierwszy przyjazd wymaga jedynie dostępnego pojazdu.
    overlaps = int(
        (
            (dep[first[has]] < arr[last[prev[has]]] + minima[has] - 1e-6)
            | (arr[first[has]] < arr[last[prev[has]]] - 1e-6)
        ).sum()
    )
    if violations or overlaps:
        raise ValueError("chronologia: jazda lub obrót poniżej minimum")
    return {
        "min_travel_s": float(travel.min()) if len(travel) else np.nan,
        "minimum_travel_fraction": float(
            np.isclose(travel, model.min_travel_s, atol=1e-6, rtol=0).mean()
        )
        if len(travel)
        else np.nan,
        "travel_violations": violations,
        "turnaround_violations": overlaps,
    }


def resource_record(net: Network, added_ids: tuple[str, ...]) -> dict:
    """Liczy planowy koszt osobnej floty i jej szczytową zajętość.

    Args:
        net: Plan z przypisanymi obiegami.
        added_ids: Kursy dodatkowe, nieobecne w baseline.

    Returns:
        Kursy, bloki, peak_vehicles, occupied_hours, in_service_hours i turn_hours.
        Dojazdy do/z zajezdni i rezerwa poza blokiem nie są wliczone.
    """
    trips = net.trips.loc[list(added_ids)]
    blocks = trips.groupby("block_key").agg(
        start=("start_s", "min"), end=("end_s", "max")
    )
    points = sorted(
        [(row.start, 1) for row in blocks.itertuples()]
        + [(row.end, -1) for row in blocks.itertuples()]
    )
    peak = active = 0
    for _, delta in points:
        active += delta
        peak = max(active, peak)
    occupied = added_resource_hours(net, added_ids)
    service = float((trips.end_s - trips.start_s).sum() / 3600)
    return {
        "added_courses": len(trips),
        "blocks": len(blocks),
        "peak_vehicles": peak,
        "occupied_hours": occupied,
        "in_service_hours": service,
        "turn_hours": occupied - service,
    }
