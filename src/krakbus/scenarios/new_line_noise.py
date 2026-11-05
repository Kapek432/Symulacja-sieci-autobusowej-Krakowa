"""Rozszerzanie pola zakłóceń bez ponownego losowania oryginalnej sieci."""

import numpy as np
import pandas as pd

from krakbus.scenarios.frequency_noise import _rng
from krakbus.sim.network import Network
from krakbus.sim.noise import Noise, ar1
from krakbus.sim.params import ModelParams


def extend_base_noise(
    original: Network,
    noise: Noise,
    target: Network,
    model: ModelParams,
    seed: int,
    horizon_s: float,
) -> Noise:
    """Dopisuje nowe odcinki i kontynuacje AR(1) do istniejącego banku.

    Args:
        original: Sieć indeksująca delta/eta i początek wymiaru odcinków noise.u.
        noise: Szum oryginalnej sieci, pozostający niezmieniony.
        target: Sieć banku z oryginalnymi odcinkami jako niezmienionym prefiksem.
        model: Wspólne parametry u, niezależne od zestawu nowej linii.
        seed: Ziarno replikacji; nowe strumienie kluczowane fizyczną parą.
        horizon_s: Wspólny nieujemny horyzont wszystkich planów [s doby].

    Returns:
        Noise z oryginalnymi delta/eta i rozszerzonym u w układzie target.segments.

    Raises:
        ValueError: Zmieniono oryginalne odcinki albo skrócono horyzont.
    """
    old_pairs = list(original.segments.itertuples(index=False, name=None))
    pairs = list(target.segments.itertuples(index=False, name=None))
    width = noise.u.shape[1]
    if (
        not np.isfinite(horizon_s)
        or horizon_s < 0
        or pairs[: len(old_pairs)] != old_pairs
    ):
        raise ValueError("niezgodny bank odcinków lub horyzont")
    n = max(width, int(horizon_s // model.u.window_s) + 1)
    u = np.empty((len(pairs), n))
    u[: len(old_pairs), :width] = noise.u
    innovation = model.u.sigma_s * np.sqrt(1 - model.u.rho**2)
    for i, pair in enumerate(pairs):
        if i < len(old_pairs):
            rng = _rng(seed, pair, "u-continuation")
            z = rng.standard_normal(n - width)
            for j in range(width, n):
                u[i, j] = model.u.rho * u[i, j - 1] + innovation * z[j - width]
        else:
            u[i] = ar1(_rng(seed, pair, "u-new"), 1, n, model.u.sigma_s, model.u.rho)[0]
    return Noise(noise.e_d, noise.delta.copy(), noise.eta.copy(), u)


def remap_new_line_noise(
    original: Network,
    noise: Noise,
    target: Network,
    model: ModelParams,
    seed: int,
    *,
    bank_network: Network,
) -> Noise:
    """Mapuje wspólny bank na wariant po tożsamości zdarzeń i odcinków.

    Args:
        original: Sieć indeksująca delta/eta zachowanych kursów.
        noise: Rozszerzony bank z extend_base_noise.
        target: Sieć wariantu, wyłącznie oryginalne lub dodatkowe kursy.
        model: Parametry nowych kursów; oryginalny szum nie jest przeliczany.
        seed: Ziarno niezależnych strumieni nowych kursów i zdarzeń.
        bank_network: Jawny słownik odcinków noise.u, wspólny dla ofert.

    Returns:
        Noise zgodny z indeksami target; e_d i zachowane losowania są wspólne.

    Raises:
        ValueError: Brak krawędzi, horyzontu lub zmienione zdarzenie oryginału.
    """
    pairs = pd.MultiIndex.from_frame(bank_network.segments[["from_stop", "to_stop"]])
    indices = pairs.get_indexer(
        pd.MultiIndex.from_frame(target.segments[["from_stop", "to_stop"]])
    )
    if (indices < 0).any() or int(
        target.stop_times.dep_s.max() // model.u.window_s
    ) >= noise.u.shape[1]:
        raise ValueError("brak odcinka lub horyzontu banku")
    keys = lambda net: pd.MultiIndex.from_frame(
        net.stop_times[["trip_id", "stop_sequence"]]
    )
    old_keys = keys(original)
    new_keys = keys(target)
    if old_keys.has_duplicates or new_keys.has_duplicates:
        raise ValueError("powtórzone zdarzenia")
    old_rows = old_keys.get_indexer(new_keys)
    old_trips = original.trips.index.get_indexer(target.trips.index)
    kept_rows = old_rows >= 0
    kept_trips = old_trips >= 0
    if (
        ~kept_rows & target.stop_times.trip_id.isin(original.trips.index).to_numpy()
    ).any():
        raise ValueError("zmienione zdarzenie oryginalnego kursu")
    delta = np.empty(len(target.trips))
    eta = np.empty(len(target.stop_times))
    delta[kept_trips] = noise.delta[old_trips[kept_trips]]
    eta[kept_rows] = noise.eta[old_rows[kept_rows]]
    for i in np.flatnonzero(~kept_trips):
        tid = target.trips.index[i]
        local = model.routes.get(str(target.trips.iloc[i].route_id), model)
        delta[i] = (
            local.loop.delta_mean_s
            + local.loop.delta_sd_s * _rng(seed, tid, "delta").standard_normal()
        )
    for i in np.flatnonzero(~kept_rows):
        row = target.stop_times.iloc[i]
        route = str(target.trips.loc[row.trip_id, "route_id"])
        local = model.routes.get(route, model)
        eta[i] = (
            _rng(seed, row.trip_id, f"eta:{row.stop_sequence}").standard_t(local.eta.df)
            * local.eta.scale_s
        )
    return Noise(noise.e_d, delta, eta, noise.u[indices].copy())
