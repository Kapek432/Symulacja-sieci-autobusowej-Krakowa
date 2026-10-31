"""Maska skierowanych odcinków i warunkowa transformacja indywidualnego eta."""

from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.scenarios.protocol import PriorityPolicy
from krakbus.sim.network import Network
from krakbus.sim.noise import Noise


def prepare_priority(net: Network, policy: PriorityPolicy) -> pd.DataFrame:
    """Wyznacza maskę odjazdów uprawnionej linii bez użycia wyników symulacji.

    Args:
        net: Sieć z wierszami stop_times i skierowanymi segmentami.
        policy: Odcinki, kierunki i półotwarte okno planowych odjazdów [s].

    Returns:
        Ramka w kolejności stop_times, z kluczami zdarzeń i eligible. Ostatni
        przystanek nie należy do żadnego odcinka wychodzącego.

    Raises:
        ValueError: Brak wskazanego odcinka, kierunku lub ekspozycji w oknie.
    """
    st = net.stop_times
    table = (
        st[["trip_id", "stop_sequence", "stop_id", "dep_s", "seg_id"]]
        .copy()
        .reset_index(drop=True)
    )
    table["route_id"] = net.trips.loc[st.trip_id, "route_id"].astype(str).to_numpy()
    table["direction_id"] = (
        net.trips.loc[st.trip_id, "direction_id"].astype(str).to_numpy()
    )
    table["to_stop"] = st.groupby("trip_id", sort=False).stop_id.shift(-1).to_numpy()
    table["eligible"] = False
    for segment in policy.segments:
        matched = (
            table.route_id.eq(segment.route_id)
            & table.direction_id.eq(segment.direction_id)
            & table.stop_id.astype(str).eq(segment.from_stop)
            & table.to_stop.astype(str).eq(segment.to_stop)
            & table.seg_id.ge(0)
        )
        exposed = matched & table.dep_s.between(
            policy.start_s, policy.end_s, inclusive="left"
        )
        if not exposed.any():
            raise ValueError(f"brak ekspozycji odcinka priorytetu: {segment}")
        table.loc[exposed, "eligible"] = True
    return table


def apply_priority(noise: Noise, mask: pd.DataFrame, eta_factor: float) -> Noise:
    """Skaluje te same realizacje eta tylko na wybranych odjazdach.

    Args:
        noise: Tablice losowań pełnej sieci w kolejności jej wierszy.
        mask: Tabela o długości eta z boolowską kolumną eligible.
        eta_factor: Mnożnik skali z [0,1]; wariancja, jeśli istnieje, skaluje się
            jego kwadratem. Znaku indywidualnej realizacji nie obcinamy.

    Returns:
        Nowy Noise z niezależną kopią eta; u, delta i e_d nie są zmieniane.

    Raises:
        ValueError: Maska nie pasuje do eta lub mnożnik jest niepoprawny.
    """
    if (
        len(mask) != len(noise.eta)
        or "eligible" not in mask
        or mask.eligible.dtype != bool
        or type(eta_factor) not in (int, float)
        or not np.isfinite(eta_factor)
        or not 0 <= eta_factor <= 1
    ):
        raise ValueError("niepoprawna maska lub mnożnik skali eta")
    eta = noise.eta.copy()
    eta[mask.eligible.to_numpy()] *= eta_factor
    return replace(noise, eta=eta)
