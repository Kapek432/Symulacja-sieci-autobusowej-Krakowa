"""Rzeczywista rezerwa przez przesunięcia kursów w zachowanych obiegach."""

from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.sim.model import trip_l_min
from krakbus.sim.network import Network
from krakbus.sim.params import ModelParams


def materialize_reserve(
    net: Network, model: ModelParams, factor: float
) -> tuple[Network, pd.DataFrame, pd.DataFrame]:
    """Skaluje rezerwę ponad minimum i przesuwa dalsze kursy obiegu.

    Args:
        net: Pełna sieć z uporządkowanymi bezpośrednimi poprzednikami, czasami
            doby GTFS [s] i kompletnymi indeksami wierszy. Nie jest modyfikowana.
        model: Parametry lokalnych minimów obrotu l_min_s [s].
        factor: Nieujemny skończony mnożnik nadwyżki ponad max(l_min, pierwszy
            postój). Wartość 1 normalizuje za krótkie przerwy, nie jest tożsamością.

    Returns:
        Nowa sieć w identycznej kolejności oraz tabele kursów i obiegów. Tabela
        kursów zawiera shift_s [s], pierwotną i nową przerwę oraz minimum [s];
        tabela obiegów zawiera zmianę rozpiętości obsługi span_change_s [s].
        Korzenie obiegów pozostają na miejscu, czasy jazdy i postoje bez zmian.

    Raises:
        ValueError: Niepoprawny mnożnik, brak lub niespójność czasów, indeksów,
            kolejności poprzedników, bloków lub minimów obrotu.
    """
    if not np.isfinite(factor) or factor < 0:
        raise ValueError("mnożnik rezerwy musi być skończony i nieujemny")
    trips, rows = net.trips.copy(deep=True), net.stop_times.copy(deep=True)
    if trips.empty or not trips.index.is_unique:
        raise ValueError("pusta sieć lub powtórzone kursy")
    count = trips.n_rows.to_numpy(int)
    first = trips.row_start.to_numpy(int)
    if (
        np.any(count < 2)
        or not np.array_equal(first, np.r_[0, count.cumsum()[:-1]])
        or count.sum() != len(rows)
        or rows.duplicated(["trip_id", "stop_sequence"]).any()
        or not np.array_equal(rows.trip_id.to_numpy(), np.repeat(trips.index, count))
    ):
        raise ValueError("niespójne indeksy wierszy kursów")
    last = first + count - 1
    arr, dep, travel = (rows[c].to_numpy(float) for c in ["arr_s", "dep_s", "t_s"])
    minimum = trip_l_min(net, model)
    if (
        not np.isfinite(np.c_[arr, dep, travel]).all()
        or not np.isfinite(minimum).all()
        or np.any(minimum < 0)
        or np.any(arr < 0)
        or np.any(dep < arr)
        or np.any(travel < 0)
        or not np.allclose(trips.start_s, dep[first], atol=1e-7, rtol=0)
        or not np.allclose(trips.end_s, arr[last], atol=1e-7, rtol=0)
    ):
        raise ValueError("niepoprawne czasy lub minimum obrotu")
    outgoing = np.ones(len(rows), dtype=bool)
    outgoing[last] = False
    pos = np.flatnonzero(outgoing)
    if not np.allclose(arr[pos + 1] - dep[pos], travel[pos], atol=1e-7, rtol=0):
        raise ValueError("niespójne czasy odcinków")
    previous = (
        pd.Series(trips.index, index=trips.index).groupby(trips.block_key).shift()
    )
    if not previous.fillna("").equals(trips.prev_trip.fillna("")):
        raise ValueError("poprzednicy nie odpowiadają kolejności w obiegach")
    at = pd.Series(np.arange(len(trips)), index=trips.index)
    parent = previous.map(at).fillna(-1).to_numpy(int)
    floor = np.maximum(minimum, dep[first] - arr[first])
    gap = np.full(len(trips), np.nan)
    target = gap.copy()
    shifts = np.zeros(len(trips))
    for p, q in enumerate(parent):
        if q < 0:
            continue
        if q >= p:
            raise ValueError("niechronologiczna kolejność poprzedników")
        gap[p] = dep[first[p]] - arr[last[q]]
        if not np.isclose(gap[p], trips.layover_in_s.iloc[p], atol=1e-7, rtol=0):
            raise ValueError("przerwa niezgodna z rozkładem")
        target[p] = floor[p] + factor * max(0.0, gap[p] - floor[p])
        shifts[p] = shifts[q] + target[p] - gap[p]
    if not np.isfinite(shifts).all():
        raise ValueError("przepełnienie przesunięć rozkładu")
    row_shift = np.repeat(shifts, count)
    rows["arr_s"] = arr + row_shift
    rows["dep_s"] = dep + row_shift
    trips["start_s"] = trips.start_s + shifts
    trips["end_s"] = trips.end_s + shifts
    trips["layover_in_s"] = target
    lineage = pd.DataFrame(
        {
            "trip_id": trips.index,
            "block_key": trips.block_key.to_numpy(),
            "shift_s": shifts,
            "original_gap_s": gap,
            "floor_s": floor,
            "new_gap_s": target,
            "normalized": gap < floor,
        }
    )
    blocks = []
    for block, group in trips.groupby("block_key", sort=False):
        ids = group.index
        original = net.trips.loc[ids]
        before = float(
            original.end_s.iloc[-1] - net.stop_times.arr_s.iloc[first[at[ids[0]]]]
        )
        after = float(group.end_s.iloc[-1] - rows.arr_s.iloc[first[at[ids[0]]]])
        # Pierwszy kurs nie jest przesuwany, więc ta różnica jest zmianą
        # planowych godzin pojazdu, bez kosztów kierowcy i dojazdów technicznych.
        blocks.append(
            {
                "block_key": block,
                "original_span_s": before,
                "new_span_s": after,
                "span_change_s": after - before,
            }
        )
    return replace(net, trips=trips, stop_times=rows), lineage, pd.DataFrame(blocks)
