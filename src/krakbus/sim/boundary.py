"""Warunek brzegowy: opoznienie startowe kursu, ktorego poprzednik w bloku jest spoza zakresu."""

import numpy as np
import pandas as pd

from krakbus.sim.model import loop_departure, trip_l_min
from krakbus.sim.network import Network
from krakbus.sim.noise import Noise
from krakbus.sim.params import ModelParams


def observed_end_delays(chains: pd.DataFrame) -> pd.Series:
    """Agreguje obserwowane opóźnienia końca kursu.

    Args:
        chains: Ramka łańcuchów z trip_id i arr_end_delay_s w sekundach.

    Returns:
        Seria indeksowana trip_id z medianą niebrakujących opóźnień końca kursu;
        kilka obserwowanych pojazdów tego samego kursu wnosi medianę ich wartości.
    """
    c = chains.dropna(subset=["arr_end_delay_s"])
    return c.groupby("trip_id")["arr_end_delay_s"].median().astype(float)


def boundary_starts(
    net: Network,
    sel: np.ndarray,
    noise: Noise,
    model: ModelParams,
    end_delays: pd.Series | None,
) -> dict[int, float]:
    """Wyznacza opóźnienie startu kursów z poprzednikiem poza wyborem.

    Kursy bez poprzednika nie otrzymują tu wpisu; silnik używa dla nich delta.
    Dla brakującej obserwacji poprzednika również stosowana jest wartość delta.

    Args:
        net: Sieć dnia z bezpośrednimi poprzednikami w blokach.
        sel: Tablica pozycji wybranych kursów w net.trips.
        noise: Szum przebiegu, w tym delta w sekundach dla wszystkich kursów.
        model: Parametry reguły pętli globalne i lokalne dla nadchodzącej linii.
        end_delays: Seria obserwowanych końcowych opóźnień [s] według trip_id;
            None wyłącza wykorzystanie obserwacji.

    Returns:
        Słownik pozycja kursu -> początkowe opóźnienie [s], obliczone z obserwacji
        poprzednika i reguły pętli albo pobrane bezpośrednio z delta.
    """
    trips = net.trips
    at = pd.Series(np.arange(len(trips)), index=trips.index)
    prev = trips["prev_trip"].map(at).to_numpy(float)
    chosen = np.zeros(len(trips), dtype=bool)
    chosen[sel] = True
    has_prev = ~np.isnan(prev)
    outside = np.zeros(len(trips), dtype=bool)
    outside[has_prev] = ~chosen[prev[has_prev].astype(int)]
    cand = np.flatnonzero(chosen & outside)
    delta = noise.delta[cand]
    if end_delays is None or end_delays.empty:
        return dict(zip(cand.tolist(), delta.tolist()))
    obs = trips["prev_trip"].iloc[cand].map(end_delays).to_numpy(float)
    lay = trips["layover_in_s"].to_numpy(float)[cand]
    start = np.where(
        np.isnan(obs),
        delta,
        loop_departure(obs, lay, trip_l_min(net, model)[cand], delta),
    )
    return dict(zip(cand.tolist(), start.tolist()))
