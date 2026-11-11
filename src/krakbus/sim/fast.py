"""Szybka sciezka doby (numpy) dla gamma = 0: rekursja po pozycji kursu w lancuchu."""

import numpy as np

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


def _offsets(
    inc: np.ndarray, trip_of_row: np.ndarray, row_start: np.ndarray
) -> np.ndarray:
    """Sumuje przyrosty od początku kursu do wiersza, bez samego wiersza.

    Args:
        inc: Przyrosty opóźnienia [s], tablica (liczba wierszy stop_times,).
        trip_of_row: Pozycja kursu każdego wiersza, o takim samym kształcie jak inc.
        row_start: Początkowy indeks wiersza każdego kursu, tablica (liczba kursów,).

    Returns:
        Tablica o kształcie inc z sumą poprzednich przyrostów w ramach kursu [s].
    """
    before = np.cumsum(inc) - inc
    return before - before[row_start[trip_of_row]]


def run_fast(
    net: Network,
    sel: np.ndarray,
    noise: Noise,
    model: ModelParams,
    starts: dict[int, float],
) -> np.ndarray:
    """Symuluje dobę przy gamma=0 przez rekursję po pozycji kursu w bloku.

    Bez interakcji między autobusami opóźnienie w wierszu jest sumą opóźnienia
    startu i wcześniejszych przyrostów kursu. Kursy pozycji k zależą tylko od
    poprzedników z wcześniejszych pozycji, co umożliwia wektoryzację.

    Args:
        net: Sieć dnia z uporządkowanymi kursami i wierszami stop_times.
        sel: Jednowymiarowa tablica pozycji kursów w net.trips.
        noise: Losowania zgodne z siecią.
        model: Parametry modelu z gamma równym zero.
        starts: Pozycja kursu -> opóźnienie startu w sekundach dla poprzednika spoza
            zakresu.

    Returns:
        Tablica (liczba wierszy stop_times,) opóźnień przyjazdu i odjazdu [s];
        NaN poza wyborem, wynik zgodny z run_simpy przy gamma=0.

    Raises:
        ValueError: gamma jest różne od zera.
    """
    if model.gamma != 0:
        raise ValueError(
            "szybka sciezka liczy tylko gamma = 0; dla gamma != 0 silnik simpy"
        )
    trips = net.trips
    row_start = trips["row_start"].to_numpy()
    n_rows = trips["n_rows"].to_numpy()
    trip_of_row = np.repeat(np.arange(len(trips)), n_rows)
    inc = base_increments(net, noise, model)
    has = net.stop_times["seg_id"].to_numpy() >= 0
    inc[has] = chronological_increment(
        inc[has], net.stop_times["t_s"].to_numpy(float)[has], model
    )
    off = _offsets(inc, trip_of_row, row_start)
    last_row = row_start + n_rows - 1
    layover = trips["layover_in_s"].to_numpy(float)
    l_min = trip_l_min(net, model)
    start = noise.delta.astype(float).copy()
    for p, d0 in starts.items():
        start[p] = d0
    order = chain_order(net, sel)
    trip = order["trip"].to_numpy()
    at_pos = order["pos"].to_numpy()
    prev = order["prev_sel"].to_numpy()
    dep = np.full(len(trips), np.nan)
    for k in range(int(at_pos.max()) + 1 if len(at_pos) else 0):
        here = at_pos == k
        p, q = trip[here], prev[here]
        d = start[p]
        inner = q >= 0
        end = dep[q[inner]] + off[last_row[q[inner]]]
        d[inner] = loop_departure(
            end, layover[p[inner]], l_min[p[inner]], noise.delta[p[inner]]
        )
        dep[p] = scheduled_start(d, model)
    delay = np.full(len(net.stop_times), np.nan)
    simulated = ~np.isnan(dep)[trip_of_row]
    delay[simulated] = dep[trip_of_row[simulated]] + off[simulated]
    return delay
