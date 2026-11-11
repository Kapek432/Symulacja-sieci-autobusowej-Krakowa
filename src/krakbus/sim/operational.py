"""Operacyjny DES z oddzielnymi przyjazdami, odjazdami i jawnym zegarem."""

import heapq
from dataclasses import dataclass

import numpy as np
import pandas as pd
import simpy

from krakbus.sim.model import (
    base_increments,
    chronological_increment,
    loop_departure,
    scheduled_start,
    trip_l_min,
)
from krakbus.sim.network import Network, chain_order
from krakbus.sim.noise import Noise
from krakbus.sim.params import ModelParams
from krakbus.sim.run import to_events

DECISION_COLUMNS = [
    "trip_id",
    "stop_sequence",
    "route_id",
    "direction_id",
    "stop_id",
    "arrival_s",
    "ready_s",
    "previous_departure_s",
    "previous_actual_trip",
    "target_headway_s",
    "hold_s",
    "departure_s",
    "reason",
]


@dataclass(frozen=True)
class OperationalResult:
    """Wynik operacyjny w kolejności wierszy pełnej sieci dnia.

    Attributes:
        arr_delay_s: Opóźnienia przyjazdu [s], NaN poza wyborem.
        dep_delay_s: Opóźnienia odjazdu [s], NaN poza wyborem.
        decisions: Decyzje wizyt kontrolnych z A/R/P/H/h/D w sekundach doby.
        chronology: Czasy rzeczywiste jazdy i postoju oraz diagnostyka minimum.
    """

    arr_delay_s: np.ndarray
    dep_delay_s: np.ndarray
    decisions: pd.DataFrame
    chronology: pd.DataFrame


def run_operational(
    net: Network,
    sel: np.ndarray,
    noise: Noise,
    model: ModelParams,
    starts: dict[int, float],
    *,
    targets: pd.DataFrame | None = None,
    max_hold_s: float | None = None,
) -> OperationalResult:
    """Symuluje wybrane kursy z zachowaniem planowego i dodatkowego postoju.

    Args:
        net: Pełna sieć z offsetami kursów i chronologicznymi stop_times.
        sel: Pozycje wybranych kursów w net.trips.
        noise: Wspólne losowania w kolejności pełnej sieci.
        model: Parametry gamma=0 i dodatniego minimum czasu jazdy [s].
        starts: Pozycja kursu -> brzegowe opóźnienie startu [s].
        targets: Tabela punktów kontroli z H, eligibility i powodami pominięcia.
        max_hold_s: Limit dodatkowego postoju [s]; None wyłącza politykę.

    Returns:
        Oddzielne tablice opóźnień i audyt rzeczywistych czasów. Zegar może
        zaczynać się przed zerem doby GTFS w jawnym wariancie historycznym.
        Domyślnie początek każdego kursu czeka co najmniej do rozkładu.

    Raises:
        ValueError: Niespójne czasy/offsety, model bez chronologii, gamma różne
            od zera albo niewykonalna kolejność kursów pojazdu.
    """
    if model.gamma != 0 or model.min_travel_s is None:
        raise ValueError("operational wymaga gamma=0 i minimum jazdy")
    st, trips = net.stop_times, net.trips
    arr, dep, travel = (st[c].to_numpy(float) for c in ("arr_s", "dep_s", "t_s"))
    row_start = trips.row_start.to_numpy(int)
    n_rows = trips.n_rows.to_numpy(int)
    chosen_rows = np.concatenate(
        [np.arange(row_start[p], row_start[p] + n_rows[p]) for p in sel]
    )
    if (
        not len(sel)
        or not np.isfinite(
            np.c_[arr[chosen_rows], dep[chosen_rows], travel[chosen_rows]]
        ).all()
        or np.any(dep[chosen_rows] < arr[chosen_rows])
        or np.any(travel[chosen_rows] < 0)
    ):
        raise ValueError("niepoprawny czas jazdy/postoju")
    for p in sel:
        rows = np.arange(row_start[p], row_start[p] + n_rows[p])
        if not np.allclose(
            arr[rows[1:]] - dep[rows[:-1]], travel[rows[:-1]], atol=1e-8, rtol=0
        ):
            raise ValueError("niespójne czasy odcinków")
    inc = base_increments(net, noise, model)
    order = chain_order(net, sel)
    children = {
        int(r.prev_sel): int(r.trip) for r in order.itertuples() if r.prev_sel >= 0
    }
    first = [int(r.trip) for r in order.itertuples() if r.prev_sel < 0]
    initial = {
        p: arr[row_start[p]]
        + float(scheduled_start(starts.get(p, float(noise.delta[p])), model))
        for p in first
    }
    if (
        not np.isfinite(list(initial.values())).all()
        or not np.isfinite(inc[chosen_rows]).all()
    ):
        raise ValueError("nieskończony czas lub przyrost")
    env = simpy.Environment(initial_time=min(0.0, min(initial.values())))
    heap = []
    at = {str(tid): p for p, tid in enumerate(trips.index)}
    l_min = trip_l_min(net, model)
    actual_arr = np.full(len(st), np.nan)
    actual_dep = actual_arr.copy()
    chronology = []
    decisions = []
    last_departure = {}
    trip_ids = trips.index.astype(str).to_numpy()
    seqs = st.stop_sequence.to_numpy(int)
    lays = trips.layover_in_s.to_numpy(float)
    target_map = {}
    if targets is not None:
        required = {
            "trip_id",
            "stop_sequence",
            "route_id",
            "direction_id",
            "stop_id",
            "target_headway_s",
            "eligible",
            "reason",
        }
        if (
            not required.issubset(targets)
            or targets.duplicated(["trip_id", "stop_sequence"]).any()
        ):
            raise ValueError("niepoprawna tabela punktów kontroli")
        target_map = {
            (str(r.trip_id), int(r.stop_sequence)): r for r in targets.itertuples()
        }
    if max_hold_s is not None and (not np.isfinite(max_hold_s) or max_hold_s < 0):
        raise ValueError("niepoprawny limit holdingu")

    def enqueue(time, phase, p, j):
        if not np.isfinite(time) or time < env.now - 1e-7:
            raise ValueError("nakładanie kursów lub cofnięcie zegara")
        heapq.heappush(heap, (float(time), phase, trip_ids[p], int(seqs[j]), j))

    for p, time in initial.items():
        enqueue(time, 1, p, row_start[p])

    def coordinator():
        while heap:
            time, phase, tid, _, j = heapq.heappop(heap)
            yield env.timeout(max(0.0, time - env.now))
            p = at[tid]
            terminal = j == row_start[p] + n_rows[p] - 1
            if phase == 1:
                actual_arr[j] = time
                enqueue(time + dep[j] - arr[j], 2, p, j)
                if terminal and p in children:
                    q = children[p]
                    delay = float(
                        loop_departure(time - arr[j], lays[q], l_min[q], noise.delta[q])
                    )
                    # Pojazd jest dostępny dopiero po przyjeździe poprzednika.
                    # Zachowujemy cały planowy postój początkowy; jeśli przekracza
                    # minimum pętli, może dodatkowo przesunąć obliczony odjazd.
                    first_arrival = max(
                        time, arr[row_start[q]] + float(scheduled_start(delay, model))
                    )
                    enqueue(first_arrival, 1, q, row_start[q])
            elif phase == 2:
                target = target_map.get((tid, int(seqs[j])))
                extra = 0.0
                if target is not None:
                    key = (
                        str(target.route_id),
                        str(target.direction_id),
                        str(target.stop_id),
                    )
                    previous = last_departure.get(key)
                    reason = target.reason
                    if max_hold_s is None:
                        reason = "disabled"
                    elif target.eligible and previous is not None:
                        extra = min(
                            max_hold_s,
                            max(
                                0.0,
                                float(target.target_headway_s) - (time - previous[0]),
                            ),
                        )
                        reason = "held" if extra > 0 else "gap_sufficient"
                    elif target.eligible:
                        reason = "no_actual_predecessor"
                    decisions.append(
                        {
                            "trip_id": tid,
                            "stop_sequence": int(seqs[j]),
                            "route_id": target.route_id,
                            "direction_id": target.direction_id,
                            "stop_id": target.stop_id,
                            "arrival_s": actual_arr[j],
                            "ready_s": time,
                            "previous_departure_s": previous[0] if previous else np.nan,
                            "previous_actual_trip": previous[1] if previous else None,
                            "target_headway_s": target.target_headway_s,
                            "hold_s": extra,
                            "departure_s": time + extra,
                            "reason": reason,
                        }
                    )
                enqueue(time + extra, 0, p, j)
            else:
                actual_dep[j] = time
                target = target_map.get((tid, int(seqs[j])))
                if target is not None:
                    last_departure[
                        (
                            str(target.route_id),
                            str(target.direction_id),
                            str(target.stop_id),
                        )
                    ] = (time, tid)
                step = float(chronological_increment(inc[j], travel[j], model))
                duration = travel[j] + step if not terminal else np.nan
                chronology.append(
                    {
                        "trip_id": tid,
                        "stop_sequence": int(seqs[j]),
                        "arrival_s": actual_arr[j],
                        "departure_s": time,
                        "dwell_s": time - actual_arr[j],
                        "travel_s": duration,
                        "min_travel_s": model.min_travel_s,
                        "floor_active": bool(
                            not terminal and inc[j] < model.min_travel_s - travel[j]
                        ),
                    }
                )
                if not terminal:
                    enqueue(time + duration, 1, p, j + 1)

    env.process(coordinator())
    env.run()
    # Wspólny blok nie może obsługiwać dwóch wybranych kursów jednocześnie.
    for _, group in trips.iloc[sel].sort_values(["start_s"]).groupby("block_key"):
        previous = -np.inf
        for tid in group.index:
            p = at[str(tid)]
            a = actual_arr[row_start[p]]
            end = actual_arr[row_start[p] + n_rows[p] - 1]
            if a < previous - 1e-7:
                raise ValueError("nakładanie kursów pojazdu")
            previous = end
    return OperationalResult(
        actual_arr - arr,
        actual_dep - dep,
        pd.DataFrame(decisions, columns=DECISION_COLUMNS),
        pd.DataFrame(chronology),
    )


def operational_events(
    net: Network, sel: np.ndarray, result: OperationalResult, run_id: str, seed: int
) -> pd.DataFrame:
    """Eksportuje istniejący schemat zdarzeń z odrębnymi opóźnieniami.

    Args:
        net: Sieć z sekundami doby GTFS i początkiem epoki.
        sel: Pozycje wybranych kursów.
        result: Tablice opóźnień przyjazdu/odjazdu [s] dla pełnej sieci.
        run_id: Nazwa realizacji.
        seed: Ziarno zapisane przy zdarzeniach.

    Returns:
        Ramka SIM_COLUMNS, z arr_ts i dep_ts w sekundach epoki.
    """
    frame = to_events(net, sel, result.arr_delay_s, run_id, seed)
    rows = np.flatnonzero(np.isfinite(result.arr_delay_s))
    frame["dep_delay_s"] = result.dep_delay_s[rows]
    frame["dep_ts"] = net.day_start + frame.dep_s + result.dep_delay_s[rows]
    return frame
