"""Projekcja kompletnych obiegów z zachowaniem pełnosieciowych losowań."""

from dataclasses import replace

import numpy as np

from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.noise import draw_noise


def project_blocks(net, selected):
    """Tworzy sieć pełnych obiegów i mapę jej wierszy do pełnej sieci."""
    trips = net.trips.iloc[selected].copy()
    rows = np.concatenate(
        [
            np.arange(int(t.row_start), int(t.row_start + t.n_rows))
            for t in trips.itertuples()
        ]
    )
    trips["row_start"] = np.r_[0, np.cumsum(trips.n_rows.to_numpy())[:-1]]
    projected = replace(
        net, trips=trips, stop_times=net.stop_times.iloc[rows].reset_index(drop=True)
    )
    return projected, rows


def projected_forecast(net, projected, positions, model, seed):
    """Losuje na pełnej sieci, a symuluje tylko całe potrzebne obiegi przy gamma=0."""
    if model.gamma != 0:
        raise ValueError("Projekcja obiegów wymaga gamma=0")
    routes = set(projected.trips.route_id.astype(str))
    # Lokalne strumienie są niezależne od siebie. Pominięcie nadpisań dla innych
    # linii nie przesuwa globalnego strumienia u, efektu dnia ani potrzebnych eta.
    scoped = replace(
        model, routes={r: p for r, p in model.routes.items() if r in routes}
    )
    if bool(scoped.routes) != bool(model.routes):
        raise ValueError("Zmiana trybu losowania delta podczas projekcji")
    full_noise = draw_noise(net, scoped, seed)
    noise = replace(
        full_noise,
        eta=full_noise.eta[positions],
        delta=full_noise.delta[net.trips.index.get_indexer(projected.trips.index)],
    )
    selected = np.arange(len(projected.trips))
    boundary = chronological_boundary(projected, selected, noise, scoped, None)
    delay = run_chronological(projected, selected, noise, scoped, boundary)
    full_delay = np.full(len(net.stop_times), np.nan)
    full_delay[positions] = delay
    return full_delay, noise.eta
