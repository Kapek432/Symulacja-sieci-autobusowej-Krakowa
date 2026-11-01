"""Sparowane miary siatki zapasu na pełnym rozkładzie dnia."""

import numpy as np
import pandas as pd

from krakbus.scenarios.shock_metrics import descendants
from krakbus.sim.network import chain_order


def measure_effect(
    net,
    selected,
    delay,
    reference,
    roots,
    thresholds,
    horizon,
    *,
    require_nonnegative=True,
):
    """Liczy zasięg przyrostu wobec dopasowanego baseline bez utraty parowania.

    Args:
        net: Pełna sieć dnia z czasami GTFS [s].
        selected: Pozycje kursów wybranego zakresu.
        delay: Tablica opóźnień wariantu [s] w kolejności stop_times.
        reference: Tablica referencji o takim samym kształcie [s].
        roots: Zbiór bezpośrednio eksponowanych trip_id.
        thresholds: Progi praktycznego przyrostu [s].
        horizon: Początek włączny i koniec wyłączny planowych przyjazdów [s].
        require_nonnegative: Czy odrzucać ujemny efekt; False dla kontrastu zapasu.

    Returns:
        Długa tabela metric/threshold_s/value/n. Główny mianownik obejmuje
        wszystkie kursy z planowym przyjazdem w horyzoncie, także bez obserwacji.

    Raises:
        ValueError: Nieskończone opóźnienie lub ujemny przyrost dodatniego szoku.
    """
    trips, st = net.trips, net.stop_times
    chosen = np.zeros(len(trips), dtype=bool)
    chosen[selected] = True
    trip_rows = np.repeat(np.arange(len(trips)), trips.n_rows.to_numpy(int))
    row_mask = chosen[trip_rows]
    if (
        not np.isfinite(delay[row_mask]).all()
        or not np.isfinite(reference[row_mask]).all()
    ):
        raise ValueError("nieskończone opóźnienie wybranych zdarzeń")
    difference = delay - reference
    if require_nonnegative and np.any(difference[row_mask] < -1e-6):
        raise ValueError("ujemny efekt dodatniego zakłócenia")
    mask = (
        row_mask
        & st.arr_s.ge(horizon[0]).to_numpy()
        & st.arr_s.lt(horizon[1]).to_numpy()
    )
    max_by_trip = np.full(len(trips), -np.inf)
    np.maximum.at(max_by_trip, trip_rows[mask], difference[mask])
    eligible = np.isfinite(max_by_trip)
    own_trips = trips.iloc[selected]
    roots = set(roots) & set(own_trips.index)
    reached = descendants(own_trips, roots) - roots
    direct = trips.index.isin(roots)
    indirect = trips.index.isin(reached)
    denominator = int(eligible.sum())
    records = []
    for threshold in thresholds:
        affected = eligible & (max_by_trip >= threshold)
        values = {
            "affected_courses": int(affected.sum()),
            "affected_fraction": float(affected.sum() / denominator)
            if denominator
            else np.nan,
            "affected_lines": trips.loc[affected, "route_id"].nunique(),
            "direct_courses": int((eligible & direct).sum()),
            "direct_affected": int((affected & direct).sum()),
            "indirect_affected": int((affected & indirect).sum()),
            "other_affected": int((affected & ~direct & ~indirect).sum()),
            "reachable_successors": int((eligible & indirect).sum()),
            "reachable_affected_fraction": (affected & indirect).sum()
            / (eligible & indirect).sum()
            if (eligible & indirect).any()
            else np.nan,
            "mean_extra_s": difference[mask].mean() if mask.any() else np.nan,
            "max_extra_s": difference[mask].max() if mask.any() else np.nan,
        }
        records.extend(
            {
                "metric": k,
                "threshold_s": float(threshold),
                "value": float(v),
                "n": denominator,
            }
            for k, v in values.items()
        )
    return pd.DataFrame(records)


def chronology_audit(net, selected, delay):
    """Wykrywa naruszenia chronologii historycznej bez przycinania wyników.

    Args:
        net: Sieć z planowymi czasami jazdy i przyjazdów [s].
        selected: Pozycje kursów symulowanych.
        delay: Tablica opóźnień [s], NaN poza wybranym zakresem.

    Returns:
        Liczby odcinków, ujemnych jazd, przejść bloków i nakładających się kursów.
        Udziały odnoszą się do pełnej doby wybranego zakresu.
    """
    trips, st = net.trips, net.stop_times
    starts = trips.row_start.to_numpy(int)
    last = starts + trips.n_rows.to_numpy(int) - 1
    positions = np.concatenate([np.arange(starts[p], last[p]) for p in selected])
    durations = st.t_s.to_numpy()[positions] + delay[positions + 1] - delay[positions]
    order = chain_order(net, selected)
    linked = order.loc[order.prev_sel.ge(0)]
    actual = st.arr_s.to_numpy() + delay
    overlaps = (
        actual[starts[linked.trip.to_numpy(int)]]
        < actual[last[linked.prev_sel.to_numpy(int)]] - 1e-6
    )
    return {
        "travel_count": len(durations),
        "negative_travel_count": int((durations < -1e-6).sum()),
        "negative_travel_fraction": float((durations < -1e-6).mean())
        if len(durations)
        else 0.0,
        "block_transitions": len(linked),
        "overlapping_trips": int(overlaps.sum()),
    }
