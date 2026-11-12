"""Macierz pełnego skanu C4 z raz wyznaczonymi przyrostami C3."""

import numpy as np
import pandas as pd

from krakbus.scenarios.shock_metrics import descendants
from krakbus.sim.model import scheduled_start, trip_l_min
from krakbus.sim.network import chain_order


def grid_delays(
    net, variants, selected, increments, delta, ends, model, hit, amplitudes
):
    """Rozwiązuje identyczne równania C3 dla całej siatki m i A naraz.

    Args:
        net: Pełna oryginalna sieć ustalająca kolejność zdarzeń i kursów.
        variants: Mnożnik -> fizyczny plan C2 w identycznej kolejności kluczy.
        selected: Pozycje kursów zakresu; ucięte krawędzie nie przenoszą szoku.
        increments: Zamrożone bazowe przyrosty kontroli m=1 [s], po jednym na wiersz.
        delta: Wspólne resztkowe opóźnienia kursów [s], po jednym na kurs.
        ends: Bank calib końcowych opóźnień poprzedników spoza zakresu [s].
        model: Gamma=0 z dodatnim min_travel_s i lokalnymi minimami obrotu [s].
        hit: Maska źródłowych odcinków pełnej sieci, wspólna dla wszystkich planów.
        amplitudes: Siatka nieujemnych amplitud [s], zaczynająca się od zera.

    Returns:
        Para: tablica opóźnień (m, A, wiersz) [s], NaN poza zakresem, oraz
        dawki po minimum jazdy (A,) [s] zsumowane tylko na wybranych odcinkach.

    Raises:
        ValueError: Niezgodne klucze/kształty, niefinitywne wymuszenia lub model.
    """
    st, tr = net.stop_times, net.trips
    first = tr.row_start.to_numpy(int)
    count = tr.n_rows.to_numpy(int)
    last = first + count - 1
    row_trip = np.repeat(np.arange(len(tr)), count)
    selected = np.asarray(selected, dtype=int)
    active = np.isin(row_trip, selected)
    inc = np.asarray(increments, float)
    delta = np.asarray(delta, float)
    hit = np.asarray(hit, bool)
    amps = np.asarray(amplitudes, float)
    if (
        model.gamma != 0
        or model.min_travel_s is None
        or model.min_travel_s <= 0
        or inc.shape != (len(st),)
        or delta.shape != (len(tr),)
        or hit.shape != (len(st),)
        or not np.isfinite(inc).all()
        or not np.isfinite(delta).all()
        or not len(amps)
        or amps[0] != 0
        or not np.isfinite(amps).all()
        or (amps < 0).any()
        or np.any(hit & st.seg_id.lt(0).to_numpy())
    ):
        raise ValueError("niepoprawne wymuszenia lub model siatki C4")
    times = []
    lays = []
    previous_ends = []
    for target in variants.values():
        if not target.trips.index.equals(tr.index) or not target.stop_times[
            ["trip_id", "stop_sequence", "t_s"]
        ].equals(st[["trip_id", "stop_sequence", "t_s"]]):
            raise ValueError("C4 wymaga identycznych kluczy i jazd")
        times.append(target.stop_times.arr_s.to_numpy(float))
        lays.append(target.trips.layover_in_s.to_numpy(float))
        previous_ends.append(
            target.trips.prev_trip.map(target.trips.end_s).to_numpy(float)
        )
    arr = np.array(times)
    lay = np.array(lays)
    minimum = trip_l_min(net, model)
    outgoing = st.seg_id.ge(0).to_numpy()
    actual_inc = inc[None, :] + amps[:, None] * hit[None, :]
    actual_inc[:, outgoing] = np.maximum(
        actual_inc[:, outgoing], model.min_travel_s - st.t_s.to_numpy()[None, outgoing]
    )
    actual_inc[:, ~outgoing] = 0
    dose = (actual_inc[:, active] - actual_inc[0, active]).sum(axis=1)
    before = np.cumsum(actual_inc, axis=1) - actual_inc
    offset = before - before[:, first[row_trip]]
    order = chain_order(net, selected)
    delay = np.full((len(variants), len(amps), len(tr)), np.nan)
    at = pd.Series(np.arange(len(tr)), index=tr.index)
    parents = tr.prev_trip.map(at).fillna(-1).to_numpy(int)
    chosen = np.zeros(len(tr), bool)
    chosen[selected] = True
    cut = selected[(parents[selected] >= 0) & ~chosen[np.maximum(parents[selected], 0)]]
    initial = np.broadcast_to(delta, (len(variants), len(tr))).copy()
    if ends is not None and len(cut):
        observed = tr.prev_trip.iloc[cut].map(ends).to_numpy(float)
        valid = np.isfinite(observed)
        p = cut[valid]
        obs = observed[valid]
        initial[:, p] = np.maximum.reduce(
            [
                np.broadcast_to(delta[p], (len(variants), len(p))),
                obs[None, :] + minimum[p] - lay[:, p],
                np.array(previous_ends)[:, p] + obs[None, :] - arr[:, first[p]],
            ]
        )
    for _, group in order.groupby("pos", sort=True):
        p = group.trip.to_numpy(int)
        q = group.prev_sel.to_numpy(int)
        start = np.broadcast_to(
            initial[:, None, p], (len(variants), len(amps), len(p))
        ).copy()
        linked = q >= 0
        if linked.any():
            child = p[linked]
            parent = q[linked]
            end = delay[:, :, parent] + offset[None, :, last[parent]]
            start[:, :, linked] = np.maximum.reduce(
                [
                    np.broadcast_to(delta[child], end.shape),
                    end + minimum[child][None, None, :] - lay[:, None, child],
                    end + arr[:, None, last[parent]] - arr[:, None, first[child]],
                ]
            )
        delay[:, :, p] = scheduled_start(start, model)
    result = delay[:, :, row_trip] + offset[None, :, :]
    result[:, :, ~active] = np.nan
    return result, dose


def grid_metrics(net, selected, delays, roots, raw):
    """Liczy miary wszystkich komórek, używając raz wyznaczonej kohorty i grafu.

    Args:
        net: Oryginalna sieć ustalająca planowe okno kohorty.
        selected: Pozycje kursów zakresu.
        delays: Opóźnienia (m,A,wiersz) [s], baseline w kolumnie A=0.
        roots: Zbiór zamrożonych źródłowych trip_id należących do zakresu.
        raw: Projekt z siatką mnożników/amplitud, horyzontem i progami [s].

    Returns:
        Długa tabela zgodna z measure_effect: metric, threshold_s, value, n
        oraz factor, amplitude_s i contrast=shock.

    Raises:
        ValueError: Niepełne zdarzenia lub ujemny efekt dodatniego szoku.
    """
    tr, st = net.trips, net.stop_times
    row_trip = np.repeat(np.arange(len(tr)), tr.n_rows.to_numpy(int))
    active = np.isin(row_trip, selected)
    if not np.isfinite(delays[:, :, active]).all():
        raise ValueError("nieskończone wybrane zdarzenia C4")
    diff = delays - delays[:, 0:1, :]
    if np.any(diff[:, :, active] < -1e-6):
        raise ValueError("ujemny efekt szoku C4")
    mask = (
        active
        & st.arr_s.ge(raw["metric_horizon_s"][0]).to_numpy()
        & st.arr_s.lt(raw["metric_horizon_s"][1]).to_numpy()
    )
    maxima = np.maximum.reduceat(
        np.where(mask[None, None, :], diff, -np.inf), tr.row_start.to_numpy(int), axis=2
    )
    eligible = np.isfinite(maxima[0, 0])
    n = int(eligible.sum())
    roots = set(roots) & set(tr.iloc[selected].index)
    reached = descendants(tr.iloc[selected], roots) - roots
    direct = tr.index.isin(roots)
    indirect = tr.index.isin(reached)
    routes = pd.factorize(tr.route_id)[0]
    means = (
        diff[:, :, mask].mean(axis=2)
        if mask.any()
        else np.full(delays.shape[:2], np.nan)
    )
    max_extra = diff[:, :, mask].max(axis=2) if mask.any() else means
    rows = []
    for i, m in enumerate(raw["layover_factors"]):
        for j, a in enumerate(raw["shock_delays_s"]):
            for threshold in sorted(
                {raw["affected_threshold_s"], *raw["sensitivity_thresholds_s"]}
            ):
                affected = eligible & (maxima[i, j] >= threshold)
                values = {
                    "affected_courses": affected.sum(),
                    "affected_fraction": affected.sum() / n if n else np.nan,
                    "affected_lines": len(np.unique(routes[affected])),
                    "direct_courses": (eligible & direct).sum(),
                    "direct_affected": (affected & direct).sum(),
                    "indirect_affected": (affected & indirect).sum(),
                    "other_affected": (affected & ~direct & ~indirect).sum(),
                    "reachable_successors": (eligible & indirect).sum(),
                    "reachable_affected_fraction": (affected & indirect).sum()
                    / (eligible & indirect).sum()
                    if (eligible & indirect).any()
                    else np.nan,
                    "mean_extra_s": means[i, j],
                    "max_extra_s": max_extra[i, j],
                }
                rows.extend(
                    {
                        "factor": m,
                        "amplitude_s": a,
                        "threshold_s": threshold,
                        "contrast": "shock",
                        "metric": k,
                        "value": float(v),
                        "n": n,
                    }
                    for k, v in values.items()
                )
    return pd.DataFrame(rows)


def grid_audit(net, variants, selected, delays, roots, model, ends):
    """Sprawdza chronologię i zasięg całej siatki bez eksportu trajektorii.

    Args:
        net: Oryginalna pełna sieć w kolejności wierszy siatki.
        variants: Mnożnik -> fizyczny plan C2.
        selected: Pozycje wybranych kursów.
        delays: Tablica opóźnień (m,A,wiersz) [s].
        roots: Stałe źródła zakresu.
        model: Parametry minimum jazdy i obrotu [s].
        ends: Bankowe opóźnienia poprzedników [s] lub None.

    Returns:
        Ramka indeksów m_index/a_index oraz liczb naruszeń i maksymalnego efektu
        poza wybranym grafem. Naruszenia blokują kontynuację przez AssertionError.

    Raises:
        AssertionError: Błędna jazda, obrót, dostępność albo propagacja poza grafem.
    """
    tr, st = net.trips, net.stop_times
    first = tr.row_start.to_numpy(int)
    last = first + tr.n_rows.to_numpy(int) - 1
    segments = np.concatenate([np.arange(first[p], last[p]) for p in selected])
    order = chain_order(net, selected)
    linked = order.loc[order.prev_sel.ge(0)]
    p, q = linked.trip.to_numpy(int), linked.prev_sel.to_numpy(int)
    rows = np.isin(np.repeat(np.arange(len(tr)), tr.n_rows.to_numpy(int)), selected)
    outside = rows & ~st.trip_id.isin(descendants(tr.iloc[selected], roots)).to_numpy()
    minima = trip_l_min(net, model)
    records = []
    for i, target in enumerate(variants.values()):
        arr = target.stop_times.arr_s.to_numpy()[None, :] + delays[i]
        dep = target.stop_times.dep_s.to_numpy()[None, :] + delays[i]
        duration = arr[:, segments + 1] - dep[:, segments]
        margin = dep[:, first[p]] - arr[:, last[q]] - minima[p]
        overlap = arr[:, first[p]] < arr[:, last[q]] - 1e-6
        assert (
            np.all(duration >= model.min_travel_s - 1e-6)
            and np.all(margin >= -1e-6)
            and not overlap.any()
        )
        boundary_checked = 0
        if ends is not None:
            selected_set = set(selected)
            for child in selected:
                previous = target.trips.prev_trip.iloc[child]
                if (
                    previous in ends
                    and previous not in tr.index[list(selected_set)]
                    and np.isfinite(ends[previous])
                ):
                    available = target.trips.loc[previous, "end_s"] + ends[previous]
                    assert np.all(arr[:, first[child]] >= available - 1e-6) and np.all(
                        dep[:, first[child]] >= available + minima[child] - 1e-6
                    )
                    boundary_checked += 1
        diff = delays[i] - delays[i, 0:1]
        assert np.allclose(diff[:, outside], 0, atol=1e-6, rtol=0)
        for j in range(delays.shape[1]):
            records.append(
                {
                    "m_index": i,
                    "a_index": j,
                    "negative_travel_count": int((duration[j] < -1e-6).sum()),
                    "overlapping_trips": int(overlap[j].sum()),
                    "minimum_turnaround_violations": int((margin[j] < -1e-6).sum()),
                    "minimum_actual_travel_s": float(duration[j].min()),
                    "outside_graph_max_abs_s": float(abs(diff[j, outside]).max())
                    if outside.any()
                    else 0.0,
                    "boundary_checked": boundary_checked,
                }
            )
    return pd.DataFrame(records)
