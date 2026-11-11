"""Jawny wariant interakcji SimPy, bez zmiany modelu legacy gamma=0."""

from dataclasses import asdict, dataclass

import numpy as np
import simpy

from krakbus.sim.boundary import boundary_starts
from krakbus.sim.model import (
    base_increments,
    chronological_increment,
    loop_departure,
    scheduled_start,
    trip_l_min,
)
from krakbus.sim.network import chain_order, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import simulate, to_events


@dataclass(frozen=True)
class InteractionPolicy:
    """Ustala zakres interakcji i przybliżonego blokowania przystanku.

    Attributes:
        gamma_scope: route dla tej samej linii i kierunku albo stop dla całego
            przystanku.
        clearance_window_s: Wymagany odstęp od odjazdu innego pojazdu w sekundach.
        blocking_gain: Udział dodatniego konfliktu czasowego przenoszony na opóźnienie
            [0, 1].

    Raises:
        ValueError: Nieznany zakres, niepoprawne skale lub blokowanie bez okna odstępu.
    """

    gamma_scope: str = "route"
    clearance_window_s: float = 0.0
    blocking_gain: float = 0.0

    def __post_init__(self):
        """Sprawdza zakres gamma i parametry blokowania.

        Raises:
            ValueError: Nieznany zakres, niedozwolone skale lub dodatnie blokowanie bez
                okna.
        """
        if (
            self.gamma_scope not in ("route", "stop")
            or not np.isfinite([self.clearance_window_s, self.blocking_gain]).all()
            or self.clearance_window_s < 0
            or not 0 <= self.blocking_gain <= 1
            or (self.blocking_gain > 0 and self.clearance_window_s == 0)
        ):
            raise ValueError("niepoprawny zakres gamma lub parametry blokowania")


@dataclass
class InteractionDelays:
    """Opóźnienia i zegary wariantu z interakcjami.

    Attributes:
        arrival_delay: Opóźnienia przyjazdu [s], tablica (liczba wierszy stop_times,).
        departure_delay: Opóźnienia odjazdu [s], taki sam układ jak arrival_delay.
        arrival_clock: Zegar symulacji przyjazdu w sekundach od początku doby GTFS.
        departure_clock: Zegar symulacji odjazdu w sekundach od początku doby GTFS.
        clock_clamps: Liczba zdarzeń z nominalnym przyjazdem przed bieżącym zegarem.
        max_clock_clamp_s: Największa korekta zegara w sekundach.
        queued_stops: Liczba zdarzeń z dodatnim blokowaniem.

    Wszystkie tablice mają NaN poza symulowanym wyborem kursów.
    """

    arrival_delay: np.ndarray
    departure_delay: np.ndarray
    arrival_clock: np.ndarray
    departure_clock: np.ndarray
    clock_clamps: int = 0
    max_clock_clamp_s: float = 0.0
    queued_stops: int = 0


def run_interactions(net, sel, noise, model, starts, policy):
    """Symuluje bloki z historią innych pojazdów na przystankach.

    Args:
        net: Sieć dnia i rozkładowe czasy w sekundach.
        sel: Pozycje wybranych kursów w net.trips.
        noise: Szum zgodny z siecią.
        model: Parametry przyrostów, gamma i pętli.
        starts: Pozycja kursu -> początkowe opóźnienie w sekundach.
        policy: Zakres gamma i parametry blokowania.

    Returns:
        Opóźnienia, zegary i liczniki diagnostyczne w InteractionDelays.

    Raises:
        ValueError: Pusty zakres, nieskończone gamma, przyrosty lub nominalne przyjazdy.
    """
    if not len(sel) or not np.isfinite(model.gamma):
        raise ValueError("pusty zakres lub niepoprawne gamma")
    inc = base_increments(net, noise, model)
    if not np.isfinite(inc).all():
        raise ValueError("niepoprawne przyrosty modelu")
    st, trips = net.stop_times, net.trips
    arr, dep = st.arr_s.to_numpy(float), st.dep_s.to_numpy(float)
    stops = st.stop_id.to_numpy()
    first, count = trips.row_start.to_numpy(), trips.n_rows.to_numpy()
    route, direction, vehicles = (
        trips.route_id.to_numpy(),
        trips.direction_id.to_numpy(),
        trips.block_key.to_numpy(),
    )
    layover, l_min = trips.layover_in_s.to_numpy(float), trip_l_min(net, model)
    result = InteractionDelays(*(np.full(len(st), np.nan) for _ in range(4)))
    history = {}
    env = simpy.Environment()

    def vehicle(chain):
        end_delay = np.nan
        for p, prev in chain:
            d = (
                float(loop_departure(end_delay, layover[p], l_min[p], noise.delta[p]))
                if prev >= 0
                else starts.get(p, float(noise.delta[p]))
            )
            d = float(scheduled_start(d, model))
            for j in range(first[p], first[p] + count[p]):
                nominal = arr[j] + d
                if not np.isfinite(nominal):
                    raise ValueError("nieskończone opóźnienie wariantu interakcji")
                yield env.timeout(max(0.0, nominal - env.now))
                clock = env.now
                correction = clock - nominal
                if correction > 0:
                    result.clock_clamps += 1
                    result.max_clock_clamp_s = max(result.max_clock_clamp_s, correction)
                result.arrival_delay[j], result.arrival_clock[j] = d, clock
                state = history.setdefault(stops[j], {})
                others = [v for k, v in state.items() if k != vehicles[p]]
                eligible = others
                if policy.gamma_scope == "route":
                    eligible = [
                        v
                        for v in others
                        if v["route"] == route[p] and v["direction"] == direction[p]
                    ]
                previous = max(eligible, key=lambda v: v["arrival"], default=None)
                step = inc[j]
                if model.gamma and previous is not None:
                    # Odejmujemy odstęp rozkładowy od rzeczywistego, oba w sekundach.
                    # Zakres historii określa, czy porównujemy tę samą linię czy cały przystanek.
                    step += model.gamma * (
                        (clock - previous["arrival"]) - (arr[j] - previous["schedule"])
                    )
                block = 0.0
                interior = first[p] < j < first[p] + count[p] - 1
                if policy.blocking_gain and interior and others:
                    available = (
                        max(v["departure"] for v in others) + policy.clearance_window_s
                    )
                    block = policy.blocking_gain * max(0.0, available - clock)
                result.queued_stops += int(block > 0)
                result.departure_delay[j] = d + block
                departure_clock = max(clock, dep[j] + d) + block
                result.departure_clock[j] = departure_clock
                state[vehicles[p]] = {
                    "arrival": clock,
                    "departure": departure_clock,
                    "schedule": arr[j],
                    "route": route[p],
                    "direction": direction[p],
                }
                yield env.timeout(max(0.0, departure_clock - env.now))
                step = chronological_increment(step, st.t_s.iloc[j], model)
                d += block + step
            end_delay = result.arrival_delay[first[p] + count[p] - 1]

    order = chain_order(net, sel)
    block = trips.block_key.to_numpy()[order.trip.to_numpy()]
    for _, group in order.groupby(block, sort=False):
        env.process(vehicle(list(zip(group.trip.tolist(), group.prev_sel.tolist()))))
    env.run()
    return result


def simulate_with_interactions(
    net, config, routes, seed, end_delays, policy, *, engine="simpy"
):
    """Tworzy zdarzenia i metadane przebiegu z interakcjami.

    Args:
        net: Sieć dnia.
        config: Konfiguracja modelu i warunku brzegowego.
        routes: Lista linii albo None dla całej sieci.
        seed: Ziarno szumu.
        end_delays: Obserwowane końce poprzedników [s], używane przy boundary=observed.
        policy: Parametry zakresu gamma i blokowania.
        engine: simpy lub fast; fast wymaga wyłączonych interakcji.

    Returns:
        Para ramki zdarzeń i słownika metadanych. SimPy dodaje clock_arr_ts
        i clock_dep_ts w sekundach epoki oraz oddzielne opóźnienia odjazdu.

    Raises:
        ValueError: Nieznany silnik, interakcje dla fast lub niepoprawne wejście
            symulacji.
    """
    if engine == "fast":
        if config.model.gamma != 0 or policy.blocking_gain != 0:
            raise ValueError("aktywne interakcje wymagają SimPy")
        events, metadata = simulate(
            net, config, routes, "interaction-calibration", seed, "fast", end_delays
        )
        return events, {
            **metadata,
            "interaction_policy": asdict(policy),
            "queued_stops": 0,
            "clock_clamps": None,
        }
    if engine != "simpy":
        raise ValueError("nieznany silnik interakcji")
    selected = select_trips(net, routes)
    noise = draw_noise(net, config.model, seed)
    starts = boundary_starts(
        net,
        selected,
        noise,
        config.model,
        end_delays if config.boundary == "observed" else None,
    )
    result = run_interactions(net, selected, noise, config.model, starts, policy)
    events = to_events(
        net,
        selected,
        result.arrival_delay,
        f"{net.service_date}_interactions_s{seed}",
        seed,
    )
    rows = np.flatnonzero(np.isfinite(result.arrival_delay))
    events["dep_delay_s"] = result.departure_delay[rows]
    events["dep_ts"] = (
        net.day_start
        + net.stop_times.dep_s.to_numpy(float)[rows]
        + result.departure_delay[rows]
    )
    events["clock_arr_ts"] = net.day_start + result.arrival_clock[rows]
    events["clock_dep_ts"] = net.day_start + result.departure_clock[rows]
    return events, {
        "engine": "simpy",
        "seed": seed,
        "routes": routes,
        "interaction_policy": asdict(policy),
        "queued_stops": result.queued_stops,
        "clock_clamps": result.clock_clamps,
        "max_clock_clamp_s": result.max_clock_clamp_s,
        "model": asdict(config.model),
        "model_variant": config.model.variant,
    }
