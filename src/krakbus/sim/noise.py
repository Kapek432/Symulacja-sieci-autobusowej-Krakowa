"""Skladniki losowe przebiegu losowane z gory, wspolne dla obu silnikow."""

import copy
import hashlib
from dataclasses import dataclass

import numpy as np

from krakbus.sim.network import Network
from krakbus.sim.params import ModelParams


@dataclass(frozen=True)
class Noise:
    """Składniki losowe jednego przebiegu, w sekundach.

    Attributes:
        e_d: Wspólny efekt dnia dodawany na każdym odcinku.
        delta: Tablica (liczba kursów,) resztkowych opóźnień odjazdu, według net.trips.
        eta: Tablica (liczba wierszy stop_times,) szumu odcinka wychodzącego.
        u: Tablica (liczba odcinków, liczba okien) wspólnych zakłóceń odcinka.
    """

    e_d: float
    delta: np.ndarray
    eta: np.ndarray
    u: np.ndarray


def ar1(
    rng: np.random.Generator, n_series: int, n_steps: int, sigma: float, rho: float
) -> np.ndarray:
    """Losuje niezależne stacjonarne szeregi AR(1).

    Args:
        rng: Generator liczb losowych, którego stan jest zużywany.
        n_series: Liczba niezależnych szeregów.
        n_steps: Liczba kroków; wymagany co najmniej jeden krok.
        sigma: Stacjonarne odchylenie standardowe szeregu w jednostkach wyniku.
        rho: Korelacja sąsiednich kroków; założenie stacjonarności wymaga abs(rho) < 1.

    Returns:
        Tablica (n_series, n_steps) o wariancji marginalnej sigma**2.
    """
    z = rng.standard_normal((n_series, n_steps))
    out = np.empty_like(z)
    out[:, 0] = sigma * z[:, 0]
    # Var(u_k) = rho**2 * sigma**2 + innov**2 = sigma**2 w stanie stacjonarnym.
    innov = sigma * np.sqrt(1.0 - rho**2)
    for k in range(1, n_steps):
        out[:, k] = rho * out[:, k - 1] + innov * z[:, k]
    return out


def draw_noise(net: Network, model: ModelParams, seed: int) -> Noise:
    """Losuje szum całej sieci dnia przed wyborem zakresu kursów.

    Stała kolejność losowań e_d, delta, eta, u umożliwia wspólne losowania
    w porównaniach wariantów. Zmiana df lokalnego eta używa osobnego strumienia linii.

    Args:
        net: Sieć dnia określająca kolejność kursów, zdarzeń i odcinków.
        model: Parametry rozkładów i szerokości okna u w sekundach.
        seed: Ziarno losowania.

    Returns:
        Szum w sekundach: delta dla kursów, eta dla wierszy i u dla odcinków i okien.
    """
    rng = np.random.default_rng(seed)
    e_d = float(rng.normal(0.0, model.day_effect_sd_s))
    delta_state = copy.deepcopy(rng) if model.routes else None
    delta = rng.normal(model.loop.delta_mean_s, model.loop.delta_sd_s, len(net.trips))
    eta_unit = rng.standard_t(model.eta.df, len(net.stop_times))
    eta = eta_unit * model.eta.scale_s
    n_win = int(net.stop_times["dep_s"].max() // model.u.window_s) + 1
    u = ar1(rng, len(net.segments), n_win, model.u.sigma_s, model.u.rho)
    if model.routes:
        route_trips = net.trips.route_id.astype(str).to_numpy()
        route_rows = (
            net.trips.loc[net.stop_times.trip_id, "route_id"].astype(str).to_numpy()
        )
        delta_unit = delta_state.standard_normal(len(net.trips))
        for route, local in model.routes.items():
            trip_mask, row_mask = route_trips == route, route_rows == route
            if (
                local.loop.delta_mean_s != model.loop.delta_mean_s
                or local.loop.delta_sd_s != model.loop.delta_sd_s
            ):
                delta[trip_mask] = (
                    local.loop.delta_mean_s
                    + local.loop.delta_sd_s * delta_unit[trip_mask]
                )
            if local.eta != model.eta:
                if local.eta.df == model.eta.df:
                    eta[row_mask] = eta_unit[row_mask] * local.eta.scale_s
                else:
                    route_key = int.from_bytes(
                        hashlib.sha256(route.encode()).digest()[:8], "little"
                    )
                    local_rng = np.random.default_rng(
                        np.random.SeedSequence([seed, route_key, 1])
                    )
                    eta[row_mask] = (
                        local_rng.standard_t(local.eta.df, int(row_mask.sum()))
                        * local.eta.scale_s
                    )
    return Noise(e_d=e_d, delta=delta, eta=eta, u=u)
