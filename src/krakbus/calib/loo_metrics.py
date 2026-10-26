"""Metryki OOS na wsparciu obserwacji; poprzednicy zawsze z pełnego GTFS."""

import numpy as np
import pandas as pd
from scipy.stats import ks_2samp

from krakbus.calib.summary import KEY


def headway_pairs(plan, values, *, min_headway_s=180, max_headway_s=3600):
    """Łączy opóźnienia par kolejnych kursów ustalonych z pełnego GTFS.

    Args:
        plan: Rozkład GTFS z datą, kursem, linią i czasami w sekundach.
        values: Kanoniczna tabela opóźnień arr_delay_s i identyfikatorów pojazdów.
        min_headway_s: Dolna granica odstępu rozkładowego w sekundach.
        max_headway_s: Górna granica odstępu rozkładowego w sekundach.

    Returns:
        Pary różnych pojazdów z błędem odstępu error_s i godziną rozkładową.

    Raises:
        ValueError: Duplikaty obserwacji/predykcji.
    """
    p = plan.sort_values(
        [
            "service_date",
            "route_id",
            "direction_id",
            "stop_id",
            "arr_s",
            "trip_id",
            "stop_sequence",
        ]
    ).copy()
    grouping = ["service_date", "route_id", "direction_id", "stop_id"]
    shifted = p.groupby(grouping, sort=False).shift(1)
    for column in ["trip_id", "stop_sequence", "arr_s", "block_key"]:
        p["prev_" + column] = shifted[column]
    gap = p.arr_s - p.prev_arr_s
    p = p.loc[
        gap.between(min_headway_s, max_headway_s)
        & p.trip_id.ne(p.prev_trip_id)
        & p.block_key.ne(p.prev_block_key)
    ].copy()
    vals = values[KEY + ["arr_delay_s", "vehicle_id"]]
    if vals.duplicated(KEY).any():
        raise ValueError("duplikaty obserwacji/predykcji")
    p = p.merge(vals, on=KEY, how="left", validate="one_to_one")
    previous = vals.rename(
        columns={
            "trip_id": "prev_trip_id",
            "stop_sequence": "prev_stop_sequence",
            "arr_delay_s": "prev_delay",
            "vehicle_id": "prev_vehicle",
        }
    )
    p = p.merge(
        previous,
        on=["service_date", "prev_trip_id", "prev_stop_sequence"],
        how="left",
        validate="many_to_one",
    )
    finite = np.isfinite(
        p[["arr_delay_s", "prev_delay"]].to_numpy(dtype=float, na_value=np.nan)
    ).all(axis=1)
    p = p.loc[finite & p.vehicle_id.ne(p.prev_vehicle)].copy()
    # Rzeczywisty odstęp minus planowany to różnica opóźnień bieżącego i poprzedniego kursu.
    p["error_s"] = p.arr_delay_s - p.prev_delay
    p["hour"] = (p.arr_s // 3600 % 24).astype(int)
    return p


def _curves(pairs, source, replication, min_n, position_bins):
    p = pairs.copy()
    p["position_bin"] = np.minimum(
        (p.position * position_bins).astype(int), position_bins - 1
    )
    base = ["service_date", "route_id", "direction_id"]

    def aggregate(key):
        frame = p.groupby(base + [key], observed=True).agg(
            n=("error_s", "size"),
            sigma_e_s=("error_s", "std"),
            q95_abs_error_s=("error_s", lambda v: np.quantile(np.abs(v), 0.95)),
        )
        frame.loc[frame.n.lt(min_n), ["sigma_e_s", "q95_abs_error_s"]] = np.nan
        return frame.reset_index().assign(source=source, replication=replication)

    return aggregate("position_bin"), aggregate("hour")


def compare_events(
    plan,
    observed,
    simulated,
    *,
    min_n=10,
    position_bins=5,
    headway_min_s=180,
    headway_max_s=3600,
):
    """Porównuje prognozy z obserwacjami na ich wspólnym, ustalonym wsparciu.

    Args:
        plan: Rozkład GTFS z datą, kursem, linią i czasami w sekundach.
        observed: Utrwalone obserwacje na ustalonym wsparciu.
        simulated: Zdarzenia symulacji z kolumną replication i opóźnieniami arr_delay_s.
        min_n: Minimalna liczebność wymagana do obliczenia statystyki.
        position_bins: Liczba przedziałów znormalizowanej pozycji na trasie.
        headway_min_s: Dolna granica odstępu rozkładowego w sekundach.
        headway_max_s: Górna granica odstępu rozkładowego w sekundach.

    Returns:
        Metryki dzienne linii, krzywe pozycji, krzywe godzinowe i pary obserwacji.

    Raises:
        ValueError: Niepoprawne progi metryk; duplikaty ustalonego wsparcia; obserwacja
            poza GTFS; brak predykcji; duplikaty predykcji; brak wymaganej predykcji na
            wsparciu obserwacji; utrata par odstępów predykcji.
    """
    if min_n < 2 or position_bins < 3 or not 0 < headway_min_s < headway_max_s:
        raise ValueError("niepoprawne progi metryk")
    obs = observed.loc[
        np.isfinite(observed.arr_delay_s.to_numpy(dtype=float, na_value=np.nan))
    ].copy()
    if obs.duplicated(KEY).any() or plan.duplicated(KEY).any():
        raise ValueError("duplikaty ustalonego wsparcia")
    obs = obs.set_index(KEY).sort_index()
    if not obs.index.isin(pd.MultiIndex.from_frame(plan[KEY])).all():
        raise ValueError("obserwacja poza GTFS")
    if simulated.empty or "replication" not in simulated:
        raise ValueError("brak predykcji")
    sims = []
    for seed, rep in simulated.groupby("replication", sort=True):
        if rep.duplicated(KEY).any():
            raise ValueError("duplikaty predykcji")
        rep = rep.set_index(KEY).reindex(obs.index)
        if not np.isfinite(
            rep.arr_delay_s.to_numpy(dtype=float, na_value=np.nan)
        ).all():
            raise ValueError("brak wymaganej predykcji na wsparciu obserwacji")
        sims.append((seed, rep))
    # RMSE porównuje obserwacje ze średnią MC, a kwantyle/KS z połączonymi replikacjami.
    # Wspólne obserwacje w replikacjach wykluczają interpretację KS jako niezależnego testu.
    mean = np.mean([rep.arr_delay_s.to_numpy(float) for _, rep in sims], axis=0)
    result = []
    for (day, route), group in obs.assign(predicted=mean).groupby(
        ["service_date", "route_id"]
    ):
        ys = group.arr_delay_s.to_numpy(float)
        xs = np.concatenate(
            [rep.loc[group.index, "arr_delay_s"].to_numpy(float) for _, rep in sims]
        )
        result.append(
            {
                "service_date": day,
                "route_id": route,
                "n": len(group),
                "n_replications": len(sims),
                "rmse_s": float(np.sqrt(np.mean((group.predicted - ys) ** 2))),
                "ks_d": float(ks_2samp(ys, xs, method="asymp").statistic),
                "observed_q95_s": float(np.quantile(ys, 0.95)),
                "simulated_q95_s": float(np.quantile(xs, 0.95)),
                "observed_tail_300": float(np.mean(ys > 300)),
                "simulated_tail_300": float(np.mean(xs > 300)),
            }
        )
    bins, hours = [], []
    obs_pairs = headway_pairs(
        plan,
        obs.reset_index(),
        min_headway_s=headway_min_s,
        max_headway_s=headway_max_s,
    )
    b, h = _curves(obs_pairs, "observed", -1, min_n, position_bins)
    bins.append(b)
    hours.append(h)
    pair_keys = pd.MultiIndex.from_frame(obs_pairs[KEY])
    for seed, rep in sims:
        pairs = headway_pairs(
            plan,
            rep.reset_index(),
            min_headway_s=headway_min_s,
            max_headway_s=headway_max_s,
        )
        if not pair_keys.isin(pd.MultiIndex.from_frame(pairs[KEY])).all():
            raise ValueError("utrata par odstępów predykcji")
        pairs = pairs.set_index(KEY).reindex(pair_keys).reset_index()
        b, h = _curves(pairs, "simulated", seed, min_n, position_bins)
        bins.append(b)
        hours.append(h)
    return (
        pd.DataFrame(result),
        pd.concat(bins, ignore_index=True),
        pd.concat(hours, ignore_index=True),
        obs_pairs,
    )


def slopes(position_curves, position_bins):
    """Estymuje trend odchylenia błędu odstępu wzdłuż znormalizowanej trasy.

    Args:
        position_curves: Krzywe sigma_e_s według pozycji na trasie i replikacji.
        position_bins: Liczba przedziałów znormalizowanej pozycji na trasie.

    Returns:
        Nachylenia w sekundach na pełną długość trasy; mniej niż trzy koszyki daje NaN.
    """
    rows = []
    for key, group in position_curves.groupby(
        ["service_date", "route_id", "direction_id", "source", "replication"]
    ):
        valid = group.loc[np.isfinite(group.sigma_e_s)]
        slope = (
            float(
                np.polyfit(
                    (valid.position_bin + 0.5) / position_bins, valid.sigma_e_s, 1
                )[0]
            )
            if len(valid) >= 3
            else np.nan
        )
        rows.append(
            dict(
                zip(
                    [
                        "service_date",
                        "route_id",
                        "direction_id",
                        "source",
                        "replication",
                    ],
                    key,
                )
            )
            | {"slope_s_per_route_fraction": slope, "n_bins": len(valid)}
        )
    return pd.DataFrame(rows)
