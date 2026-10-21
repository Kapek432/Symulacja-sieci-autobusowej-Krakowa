"""CRN remapping by immutable trip/event identity after topology changes."""

import hashlib

import numpy as np
import pandas as pd

from krakbus.sim.network import Network
from krakbus.sim.noise import Noise
from krakbus.sim.params import ModelParams


def validate_frequency_horizon(original: Network, target: Network) -> None:
    if not original.segments.equals(target.segments):
        raise ValueError("S3 wymaga oryginalnych segmentów u")
    if (
        target.stop_times.dep_s.max() > original.stop_times.dep_s.max()
        or target.stop_times.arr_s.max() > original.stop_times.arr_s.max()
        or target.stop_times.dep_s.min() < 0
    ):
        raise ValueError("przekroczony bazowy horyzont sieci/u")


def _rng(seed, trip, kind):
    key = int.from_bytes(
        hashlib.sha256(f"{trip}|{kind}".encode()).digest()[:16], "little"
    )
    return np.random.default_rng(np.random.SeedSequence([seed, key]))


def remap_frequency_noise(
    original: Network, target: Network, noise: Noise, model: ModelParams, seed: int
) -> Noise:
    validate_frequency_horizon(original, target)
    old_trips = original.trips.index.get_indexer(target.trips.index)
    delta = np.empty(len(target.trips))
    kept = old_trips >= 0
    delta[kept] = noise.delta[old_trips[kept]]
    old_keys = pd.MultiIndex.from_frame(
        original.stop_times[["trip_id", "stop_sequence"]]
    )
    keys = pd.MultiIndex.from_frame(target.stop_times[["trip_id", "stop_sequence"]])
    old_rows = old_keys.get_indexer(keys)
    eta = np.empty(len(keys))
    kept_rows = old_rows >= 0
    eta[kept_rows] = noise.eta[old_rows[kept_rows]]
    for pos in np.flatnonzero(~kept):
        tid = target.trips.index[pos]
        local = model.routes.get(str(target.trips.iloc[pos].route_id), model)
        delta[pos] = _rng(seed, tid, "delta").normal(
            local.loop.delta_mean_s, local.loop.delta_sd_s
        )
        rows = np.flatnonzero(target.stop_times.trip_id.eq(tid))
        for row in rows:
            seq = target.stop_times.iloc[row].stop_sequence
            eta[row] = (
                _rng(seed, tid, f"eta:{seq}").standard_t(local.eta.df)
                * local.eta.scale_s
            )
    if (
        ~kept_rows & target.stop_times.trip_id.isin(original.trips.index).to_numpy()
    ).any():
        raise ValueError("zmieniona tożsamość zdarzeń zachowanego kursu")
    return Noise(noise.e_d, delta, eta, noise.u)
