"""Jawne ablacje grafu/szumu i warunkowa diagnostyka efektu dnia."""

from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY
from krakbus.sim.network import Network
from krakbus.sim.noise import Noise
from krakbus.sim.params import SimConfig, local_params

VARIANTS = {
    "m3",
    "no_chains",
    "no_cross_route_blocks",
    "no_u",
    "no_day_effect",
    "no_interactions",
    "m3_known_day",
}


def transform_network(net: Network, variant: str) -> Network:
    """Odłącza poprzedników kursów zgodnie z wybraną ablacją grafu.

    Args:
        net: Sieć rozkładowa jednego dnia obsługi z kolejnością kursów i przystanków.
        variant: Identyfikator wariantu modelu lub ablacji.

    Returns:
        Sieć z przeliczonymi kluczami bloków; dla wariantu bez zmian oryginalna sieć.

    Raises:
        ValueError: Gdy identyfikator ablacji nie jest obsługiwany.
    """
    if variant not in VARIANTS:
        raise ValueError("nieznana ablacja grafu")
    if variant not in ("no_chains", "no_cross_route_blocks"):
        return net
    trips = net.trips.copy()
    if variant == "no_chains":
        cut = pd.Series(True, index=trips.index)
    else:
        previous_route = trips.prev_trip.map(trips.route_id)
        cut = trips.prev_trip.notna() & previous_route.ne(trips.route_id)
    trips.loc[cut, "prev_trip"] = None
    trips.loc[cut, "layover_in_s"] = np.nan
    # Po przecięciu poprzedników korzeń identyfikuje nowy łańcuch wewnątrz starego bloku.
    roots = {}
    for trip, row in trips.iterrows():
        roots[trip] = (
            roots.get(row.prev_trip, trip) if pd.notna(row.prev_trip) else trip
        )
    trips["block_key"] = [
        str(block) + "|root:" + str(roots[t]) for t, block in trips.block_key.items()
    ]
    trips["blk_idx"] = trips.groupby("block_key", sort=False).cumcount()
    return replace(net, trips=trips)


def transform_noise(
    noise: Noise, variant: str, *, day_effect: float | None = None
) -> Noise:
    """Wyłącza wybrane składowe szumu lub podstawia warunkowy efekt dnia.

    Args:
        noise: Wylosowane składowe szumu modelu w sekundach.
        variant: Identyfikator wariantu modelu lub ablacji.
        day_effect: Warunkowy efekt dnia w sekundach; wymagany dla `m3_known_day`.

    Returns:
        Szum odpowiedni dla ablacji; niezmienione składowe zachowują wartości i
        kolejność.

    Raises:
        ValueError: Gdy ablacja jest nieznana lub wymagany efekt dnia nie jest
            skończony.
    """
    if variant not in VARIANTS:
        raise ValueError("nieznana ablacja szumu")
    if variant == "no_u":
        return replace(noise, u=np.zeros_like(noise.u))
    if variant == "no_day_effect":
        return replace(noise, e_d=0.0)
    if variant == "m3_known_day":
        if day_effect is None or not np.isfinite(day_effect):
            raise ValueError("brak oszacowania warunkowego efektu dnia")
        return replace(noise, e_d=float(day_effect))
    return noise


def remap_noise(noise: Noise, original: Network, target: Network) -> Noise:
    """Dopasowuje szum do sieci docelowej według tożsamości kursów i odcinków.

    Args:
        noise: Wylosowane składowe szumu modelu w sekundach.
        original: Sieć, dla której pierwotnie wylosowano szum.
        target: Sieć po ablacji, zawierająca wyłącznie identyfikatory obecne w sieci
            oryginalnej.

    Returns:
        Szum indeksowany kolejnością kursów, przystanków i odcinków sieci docelowej.

    Raises:
        ValueError: Gdy sieć docelowa zawiera nowe identyfikatory kursów, przystanków
            lub odcinków.
    """
    trip_index = original.trips.index.get_indexer(target.trips.index)
    row_keys = ["trip_id", "stop_sequence"]
    rows = pd.MultiIndex.from_frame(original.stop_times[row_keys]).get_indexer(
        pd.MultiIndex.from_frame(target.stop_times[row_keys])
    )
    segment_keys = ["from_stop", "to_stop"]
    segments = pd.MultiIndex.from_frame(original.segments[segment_keys]).get_indexer(
        pd.MultiIndex.from_frame(target.segments[segment_keys])
    )
    if any((indices < 0).any() for indices in (trip_index, rows, segments)):
        raise ValueError("ablacja wprowadziła nowe identyfikatory szumu")
    return Noise(noise.e_d, noise.delta[trip_index], noise.eta[rows], noise.u[segments])


def estimate_day_effect(
    training_model: SimConfig, plan: pd.DataFrame, observed: pd.DataFrame
) -> pd.DataFrame:
    """Szacuje warunkowy efekt dnia ze średniej reszt przyrostów opóźnienia.

    Args:
        training_model: Parametry modelu dopasowanego na zbiorze kalibracyjnym.
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        observed: Obserwowane zdarzenia z kluczem (`service_date`, `trip_id`,
            `stop_sequence`) i opóźnieniami w sekundach.

    Returns:
        Tabela `service_date`, `e_d_s`, `n`, `conditional`, `status`; efekt w sekundach.
        Brak par daje NaN i status `no_pairs`.

    Raises:
        ValueError: Gdy plan nie zawiera sąsiedztwa GTFS `next_sequence`.
    """
    if "next_sequence" not in plan:
        raise ValueError("plan wymaga sąsiedztwa GTFS")
    values = observed[KEY + ["arr_delay_s", "dep_delay_s"]]
    current = plan.merge(values, on=KEY, validate="one_to_one")
    following = values[KEY + ["arr_delay_s"]].rename(
        columns={"stop_sequence": "next_sequence", "arr_delay_s": "next_delay_s"}
    )
    pairs = current.merge(
        following,
        on=["service_date", "trip_id", "next_sequence"],
        validate="many_to_one",
    )
    pairs = pairs.loc[
        np.isfinite(pairs.dep_delay_s) & np.isfinite(pairs.next_delay_s)
    ].copy()
    drift = []
    for row in pairs.itertuples(index=False):
        local = local_params(training_model.model, str(row.route_id))
        hour = int(row.dep_s // 3600 % 24)
        period = next(
            (
                p
                for p, (start, end) in training_model.model.periods.items()
                if start <= hour < end
            ),
            "poza",
        )
        # Dryf w s/min mnożymy przez rozkładowy czas jazdy w minutach.
        drift.append(local.drift_s_per_min[period] * row.t_s / 60)
    # To diagnostyka warunkowa: efekt używa obserwacji ocenianego dnia, nie prognoza ex ante.
    pairs["residual"] = pairs.next_delay_s - pairs.dep_delay_s - np.asarray(drift)
    result = []
    for day in sorted(plan.service_date.unique()):
        group = pairs.loc[pairs.service_date.eq(day)]
        result.append(
            {
                "service_date": day,
                "e_d_s": float(group.residual.mean()) if len(group) else np.nan,
                "n": len(group),
                "conditional": True,
                "status": "ok" if len(group) else "no_pairs",
            }
        )
    return pd.DataFrame(result)
