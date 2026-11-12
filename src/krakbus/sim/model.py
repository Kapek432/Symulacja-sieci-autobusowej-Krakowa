"""Rownania modelu wspolne dla obu silnikow: przyrost opoznienia na odcinku i regula petli."""

import numpy as np

from krakbus.sim.network import Network
from krakbus.sim.noise import Noise
from krakbus.sim.params import OFF_PEAK, ModelParams, local_params


def chronological_increment(
    step: np.ndarray | float, travel_s: np.ndarray | float, model: ModelParams
) -> np.ndarray | float:
    """Ogranicza przyrost opóźnienia, aby zachować minimalny czas jazdy.

    Args:
        step: Przyrost opóźnienia po uwzględnieniu gamma, w sekundach; skalar lub
            tablica.
        travel_s: Rozkładowy czas od odjazdu do kolejnego przyjazdu, bez postoju, w
            sekundach.
        model: Parametry; min_travel_s=None pozostawia równania legacy bez ograniczenia.

    Returns:
        Przyrost w sekundach, z rozgłaszaniem tablic NumPy; w legacy niezmienione step.
    """
    if model.min_travel_s is None:
        return step
    # Czas rzeczywisty to travel_s + step, więc step >= minimum - travel_s.
    return np.maximum(step, model.min_travel_s - travel_s)


def base_increments(net: Network, noise: Noise, model: ModelParams) -> np.ndarray:
    """Wyznacza przyrosty opóźnienia przed składnikiem gamma.

    Pora i okno u wynikają z rozkładowego odjazdu. Lokalne parametry linii
    zastępują dryf, lecz wspólny efekt dnia i u pozostają globalne.

    Args:
        net: Sieć dnia z czasem odcinka t_s i identyfikatorem seg_id.
        noise: Szum zgodny z kolejnością kursów i wierszy sieci.
        model: Parametry dryfu w sekundach na minutę oraz składników losowych.

    Returns:
        Tablica (liczba wierszy stop_times,) w sekundach; ostatni przystanek kursu ma 0.
    """
    st = net.stop_times
    dep = st["dep_s"].to_numpy(float)
    hour = (dep // 3600) % 24
    drift = np.full(len(st), model.drift_s_per_min[OFF_PEAK])
    for name, (h0, h1) in model.periods.items():
        drift[(hour >= h0) & (hour < h1)] = model.drift_s_per_min[name]
    if model.routes:
        route_of_row = net.trips.loc[st.trip_id, "route_id"].astype(str).to_numpy()
        for route, local in model.routes.items():
            mask = route_of_row == route
            drift[mask] = local.drift_s_per_min[OFF_PEAK]
            for name, (h0, h1) in model.periods.items():
                drift[mask & (hour >= h0) & (hour < h1)] = local.drift_s_per_min[name]
    seg = st["seg_id"].to_numpy()
    has = seg >= 0
    u = np.zeros(len(st))
    u[has] = noise.u[seg[has], (dep[has] // model.u.window_s).astype(int)]
    # Dryf ma jednostkę s/min; dzielenie czasu jazdy [s] przez 60 daje minuty.
    inc = drift * st["t_s"].to_numpy(float) / 60 + noise.e_d + u + noise.eta
    inc[~has] = 0.0
    return inc


def loop_departure(
    end_delay: np.ndarray | float,
    layover_s: np.ndarray | float,
    l_min_s: float,
    delta: np.ndarray | float,
) -> np.ndarray | float:
    """Wyznacza opóźnienie odjazdu kolejnego kursu z reguły pętli.

    Args:
        end_delay: Opóźnienie na końcu poprzedniego kursu w sekundach.
        layover_s: Rozkładowa przerwa między kursami w sekundach.
        l_min_s: Minimalny postój wymagany przez model w sekundach.
        delta: Resztkowe opóźnienie odjazdu w sekundach.

    Returns:
        Maksimum ograniczenia gotowości pojazdu i delta, z rozgłaszaniem tablic NumPy.
    """
    # Przerwa rozkładowa pochłania opóźnienie, ale pojazd musi odbyć l_min_s postoju.
    # Maksimum zachowuje dolne ograniczenie odjazdu narzucone przez resztkowe delta.
    return np.maximum(end_delay + l_min_s - layover_s, delta)


def trip_l_min(net: Network, model: ModelParams) -> np.ndarray:
    """Wybiera wymagany postój przed odjazdem nadchodzącego kursu.

    Args:
        net: Sieć z identyfikatorem linii każdego kursu.
        model: Globalne i lokalne parametry pętli.

    Returns:
        Tablica (liczba kursów,) minimów postoju w sekundach, w kolejności net.trips.
        Nowy wariant uwzględnia maksimum parametru l_min i pełnego planowanego
        postoju początkowego. Historyczny wariant zachowuje sam parametr l_min.
    """
    minimum = np.array(
        [local_params(model, r).loop.l_min_s for r in net.trips.route_id], dtype=float
    )
    if model.not_before_schedule:
        first = net.trips.row_start.to_numpy(int)
        dwell = (net.stop_times.dep_s - net.stop_times.arr_s).to_numpy(float)[first]
        # Odjazd musi zostawić pełny postój po przyjeździe pojazdu z poprzedniego
        # kursu; samo l_min może być krótsze od planowanego postoju początkowego.
        minimum = np.maximum(minimum, dwell)
    return minimum


def scheduled_start(
    delay: np.ndarray | float, model: ModelParams
) -> np.ndarray | float:
    """Nakłada rozkładową dolną granicę opóźnienia na początku kursu.

    Args:
        delay: Opóźnienie początku kursu [s], po uwzględnieniu dostępności
            pojazdu i minimum obrotu; skalar lub tablica.
        model: Parametry z jawną regułą not_before_schedule.

    Returns:
        Opóźnienie [s] o tym samym kształcie, nieujemne w nowym wariancie.
        Historyczny wariant zwraca delay bez zmian. Reguła nie dotyczy
        przystanków pośrednich i nie usuwa dodatniego spóźnienia.
    """
    return np.maximum(delay, 0.0) if model.not_before_schedule else delay
