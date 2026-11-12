"""Interakcje gamma w SimPy z jednym fizycznym zegarem przyjazdu i odjazdu."""

import numpy as np
import simpy

from krakbus.sim.interactions import InteractionDelays, InteractionPolicy
from krakbus.sim.model import loop_departure, scheduled_start, trip_l_min
from krakbus.sim.network import chain_order


class InteractionDomainError(ValueError):
    """Oznacza przekroczenie jawnej granicy zastosowania modelu.

    Attributes:
        delay_s: Pierwsze opóźnienie [s] przekraczające granicę.
    """

    def __init__(self, delay_s):
        """Zapisuje opóźnienie, które unieważnia całą realizację.

        Args:
            delay_s: Opóźnienie [s] przekraczające ustalony limit.
        """
        self.delay_s = float(delay_s)
        # SimPy odtwarza wyjątek przez type(error)(*error.args).
        # args musi zachować liczbę, z której można ponownie ustawić delay_s.
        super().__init__(self.delay_s)


def run_chronological_interactions(
    net, selected, increments, delta, model, starts, scope, *, max_delay_s=None
):
    """Przenosi interakcje M3 na chronologiczny wariant modelu.

    Args:
        net: Oryginalny rozkład dnia, czasy doby GTFS w sekundach.
        selected: Pozycje kursów; brak bezpośredniego poprzednika ucina łańcuch.
        increments: Zamrożone bazowe przyrosty [s] na każdy wiersz stop_times.
        delta: Resztkowe opóźnienia [s] na każdy kurs pełnej sieci.
        model: Gamma>=0, min_travel_s>0 oraz lokalne minima obrotu [s].
        starts: Opóźnienia pierwszych przyjazdów brzegów [s], uwzględniające bank.
        scope: route (ta sama linia i kierunek) albo stop (wszystkie linie).
        max_delay_s: Opcjonalna dodatnia granica opóźnienia [s]; przekroczenie
            unieważnia cały przebieg, bez obcinania zegara lub przyrostów.

    Returns:
        InteractionDelays, gdzie zegar=plan+opóźnienie. Zachowuje cały planowy
        postój, minimum jazdy i dostępność pojazdu. Brak blokowania i holdingu.

    Raises:
        ValueError: Niepoprawny model, wymuszenia, rozkład albo pusty wybór.
        InteractionDomainError: Opóźnienie przekracza max_delay_s.
        AssertionError: Niefinitywny zegar lub brak dostępności pojazdu.
    """
    InteractionPolicy(scope)
    if max_delay_s is not None and (not np.isfinite(max_delay_s) or max_delay_s <= 0):
        raise ValueError("niepoprawna granica opóźnienia")

    def check_domain(delay):
        if max_delay_s is not None and delay > max_delay_s:
            raise InteractionDomainError(delay)

    selected = np.asarray(selected, int)
    inc, delta = np.asarray(increments, float), np.asarray(delta, float)
    tr, st = net.trips, net.stop_times
    if (
        not len(selected)
        or not np.isfinite(model.gamma)
        or model.gamma < 0
        or model.min_travel_s is None
        or not np.isfinite(model.min_travel_s)
        or model.min_travel_s <= 0
        or inc.shape != (len(st),)
        or delta.shape != (len(tr),)
        or not np.isfinite(inc).all()
        or not np.isfinite(delta).all()
    ):
        raise ValueError("niepoprawny model chronologicznych interakcji")
    arr, dep, travel = (st[k].to_numpy(float) for k in ["arr_s", "dep_s", "t_s"])
    first = tr.row_start.to_numpy(int)
    last = first + tr.n_rows.to_numpy(int) - 1
    active = np.concatenate([np.arange(first[p], last[p] + 1) for p in selected])
    outgoing = np.concatenate([np.arange(first[p], last[p]) for p in selected])
    if (
        not np.isfinite(np.c_[arr[active], dep[active], travel[active]]).all()
        or np.any(dep[active] < arr[active])
        or np.any(travel[outgoing] < 0)
        or not np.allclose(
            arr[outgoing + 1] - dep[outgoing], travel[outgoing], atol=1e-7, rtol=0
        )
    ):
        raise ValueError("niespójny rozkład odcinków")
    expected = tr.start_s - tr.prev_trip.map(tr.end_s)
    if not np.allclose(
        tr.layover_in_s.iloc[selected],
        expected.iloc[selected],
        equal_nan=True,
        atol=1e-7,
        rtol=0,
    ):
        raise ValueError("zapas niezgodny z rozkładem")
    minima = trip_l_min(net, model)
    if not np.isfinite(minima[selected]).all() or np.any(minima[selected] < 0):
        raise ValueError("niepoprawne minimum obrotu")
    stops, routes, directions, blocks = (
        st.stop_id.to_numpy(),
        tr.route_id.to_numpy(),
        tr.direction_id.to_numpy(),
        tr.block_key.to_numpy(),
    )
    lays = tr.layover_in_s.to_numpy(float)
    order = chain_order(net, selected)
    children = {int(q): int(p) for p, q in zip(order.trip, order.prev_sel) if q >= 0}
    linked = order.prev_sel[order.prev_sel.ge(0)]
    if linked.duplicated().any():
        raise ValueError("rozgałęziony obieg")
    roots = order.loc[order.prev_sel.lt(0), "trip"].to_numpy(int)
    initial = {p: float(starts.get(p, delta[p])) for p in roots}
    if not np.isfinite(list(initial.values())).all():
        raise ValueError("nieskończone warunki brzegowe")
    env = simpy.Environment(
        initial_time=min(0.0, min(arr[first[p]] + initial[p] for p in roots))
    )
    history = {}
    result = InteractionDelays(*(np.full(len(st), np.nan) for _ in range(4)))

    def vehicle(root):
        p, previous = root, -1
        while True:
            d = (
                initial[p]
                if previous < 0
                else max(
                    float(
                        loop_departure(
                            result.arrival_delay[last[previous]],
                            lays[p],
                            minima[p],
                            delta[p],
                        )
                    ),
                    result.arrival_clock[last[previous]] - arr[first[p]],
                )
            )
            d = float(scheduled_start(d, model))
            check_domain(d)
            target = arr[first[p]] + d
            assert target >= env.now - 1e-6 and np.isfinite(target)
            yield env.timeout(max(0.0, target - env.now))
            for j in range(first[p], last[p] + 1):
                clock = float(env.now)
                d = clock - arr[j]
                check_domain(d)
                result.arrival_delay[j], result.arrival_clock[j] = d, clock
                departure = clock + dep[j] - arr[j]
                result.departure_clock[j] = departure
                result.departure_delay[j] = departure - dep[j]
                key = (
                    (stops[j], routes[p], directions[p])
                    if scope == "route"
                    else stops[j]
                )
                state = history.setdefault(key, {})
                # Najnowszy przyjazd innego pojazdu, także gdy ten pojazd minął
                # już przystanek. Pominięte linie nie należą do historii zakresu.
                others = [value for block, value in state.items() if block != blocks[p]]
                prev = max(others, key=lambda value: value[0], default=None)
                step = inc[j]
                if j < last[p] and prev is not None and model.gamma:
                    # Błąd odstępu = opóźnienie bieżącego minus opóźnienie
                    # poprzedniego przyjazdu. Dodatnia gamma wzmacnia nierówności.
                    step += model.gamma * ((clock - prev[0]) - (arr[j] - prev[1]))
                state[blocks[p]] = (clock, arr[j])
                yield env.timeout(max(0.0, departure - env.now))
                if j < last[p]:
                    duration = max(float(model.min_travel_s), travel[j] + step)
                    check_domain(departure + duration - arr[j + 1])
                    assert np.isfinite(duration)
                    yield env.timeout(duration)
            previous = p
            if p not in children:
                break
            p = children[p]

    for root in roots:
        env.process(vehicle(int(root)))
    env.run()
    return result
