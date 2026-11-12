"""Wektorowy baseline gamma=0 z fizyczną chronologią istniejących obiegów."""

import numpy as np

from krakbus.sim.boundary import boundary_starts
from krakbus.sim.fast import _offsets
from krakbus.sim.model import (
    base_increments,
    chronological_increment,
    loop_departure,
    scheduled_start,
    trip_l_min,
)
from krakbus.sim.network import chain_order


def chronological_boundary(net, selected, noise, model, end_delays):
    """Wyznacza opóźnienie pierwszego przyjazdu z dostępności poprzednika.

    Args:
        net: Pełna sieć z oryginalnym rozkładem i poprzednikami.
        selected: Pozycje wybranych kursów.
        noise: Wspólne losowania w pełnej kolejności sieci.
        model: Model gamma=0 z dodatnim minimum jazdy [s].
        end_delays: Bankowe końcowe opóźnienia uciętych poprzedników [s].

    Returns:
        Pozycja kursu -> opóźnienie pierwszego przyjazdu [s]. Zachowuje cały
        planowy postój początkowy i minimum obrotu; brak końca bankowego
        pozostawia dotychczasowy fallback delta bez gwarancji nieznanej historii.
    """
    starts = boundary_starts(net, selected, noise, model, end_delays)
    if end_delays is None or end_delays.empty:
        return starts
    st, trips = net.stop_times, net.trips
    for p, delay in starts.items():
        previous = trips.prev_trip.iloc[p]
        if previous not in end_delays or not np.isfinite(end_delays[previous]):
            continue
        available = float(trips.loc[previous, "end_s"] + end_delays[previous])
        first = int(trips.row_start.iloc[p])
        starts[p] = max(delay, available - float(st.arr_s.iloc[first]))
    return starts


def run_chronological(net, selected, noise, model, starts, *, not_before_schedule=None):
    """Symuluje niezmieniony rozkład z dodatnią jazdą i dostępnością pojazdu.

    Args:
        net: Sieć z rzeczywistym planowym layover_in_s zgodnym ze start_s/end_s.
        selected: Pozycje kursów w pełnej sieci; pominięty poprzednik ucina graf.
        noise: Bazowe losowania zgodne z pełną siecią.
        model: Gamma=0 i min_travel_s>0 [s], z lokalnymi minimami obrotu.
        starts: Opóźnienia pierwszych przyjazdów [s] dla brzegów wyboru.
        not_before_schedule: Czy początkowy odjazd każdego wybranego kursu ma
            nastąpić najwcześniej o godzinie rozkładowej. Dodatkowe czekanie
            przesuwa cały kurs i może przejść na następne kursy pojazdu.
            None wybiera regułę z model.not_before_schedule. Reguła dotyczy
            wyłącznie początku kursu, przy zachowaniu planowego postoju.

    Returns:
        Opóźnienia przyjazdów i odjazdów [s] w kolejności stop_times, NaN poza
        wyborem. Zachowuje pełen planowy postój, także na początku kursu.
        Jest wariantem baseline, bez holdingu i bez mnożnika efektywnego zapasu.

    Raises:
        ValueError: Niechronologiczny model, niespójne czasy lub sztucznie zmieniony
            zapas bez odpowiedniej zmiany rozkładu.
    """
    if model.gamma != 0 or model.min_travel_s is None or model.min_travel_s <= 0:
        raise ValueError("chronologia wymaga gamma=0 i dodatniego minimum jazdy")
    trips, st = net.trips, net.stop_times
    first = trips.row_start.to_numpy(int)
    count = trips.n_rows.to_numpy(int)
    last = first + count - 1
    if not len(selected):
        return np.full(len(st), np.nan)
    arr, dep, travel = (st[c].to_numpy(float) for c in ["arr_s", "dep_s", "t_s"])
    chosen = np.zeros(len(trips), dtype=bool)
    chosen[selected] = True
    trip_rows = np.repeat(np.arange(len(trips)), count)
    active = chosen[trip_rows]
    if (
        not np.isfinite(np.c_[arr[active], dep[active], travel[active]]).all()
        or np.any(dep[active] < arr[active])
        or np.any(travel[active] < 0)
    ):
        raise ValueError("niespójne czasy jazdy lub postoju")
    positions = np.concatenate([np.arange(first[p], last[p]) for p in selected])
    if not np.allclose(
        arr[positions + 1] - dep[positions], travel[positions], atol=1e-7, rtol=0
    ):
        raise ValueError("niespójny rozkład odcinków")
    expected_layover = trips.start_s - trips.prev_trip.map(trips.end_s)
    has_prev = trips.prev_trip.notna() & chosen
    if not np.allclose(
        trips.loc[has_prev, "layover_in_s"],
        expected_layover[has_prev],
        atol=1e-7,
        rtol=0,
    ):
        raise ValueError("zmieniony zapas bez zmiany rozkładu")
    inc = base_increments(net, noise, model)
    outgoing = st.seg_id.to_numpy() >= 0
    inc[outgoing] = chronological_increment(inc[outgoing], travel[outgoing], model)
    if not np.isfinite(inc).all():
        raise ValueError("nieskończony przyrost")
    offset = _offsets(inc, trip_rows, first)
    lmin = trip_l_min(net, model)
    lays = trips.layover_in_s.to_numpy(float)
    initial = noise.delta.astype(float).copy()
    for p, delay in starts.items():
        initial[p] = delay
    if not np.isfinite(initial[selected]).all():
        raise ValueError("nieskończony start")
    delays = np.full(len(trips), np.nan)
    order = chain_order(net, selected)
    for _, group in order.groupby("pos", sort=True):
        p = group.trip.to_numpy(int)
        q = group.prev_sel.to_numpy(int)
        d = initial[p].copy()
        linked = q >= 0
        previous_delay = delays[q[linked]] + offset[last[q[linked]]]
        # Reguła pętli wyznacza ograniczenie odjazdu; ten sam shift zachowuje
        # pełny postój. Pierwszy przyjazd nie może poprzedzać pojazdu.
        departure_delay = loop_departure(
            previous_delay, lays[p[linked]], lmin[p[linked]], noise.delta[p[linked]]
        )
        availability_delay = (
            arr[last[q[linked]]] + previous_delay - arr[first[p[linked]]]
        )
        d[linked] = np.maximum(departure_delay, availability_delay)
        if not_before_schedule is None:
            d = scheduled_start(d, model)
        elif not_before_schedule:
            d = np.maximum(d, 0.0)
        delays[p] = d
    result = np.full(len(st), np.nan)
    result[active] = delays[trip_rows[active]] + offset[active]
    return result
