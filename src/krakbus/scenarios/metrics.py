"""Miary realizacji: opóźnienia, błędy odstępów, pętle i zależności odcinków."""

from itertools import combinations

import numpy as np
import pandas as pd

from krakbus.calib.loo_metrics import headway_pairs
from krakbus.calib.summary import KEY
from krakbus.validation.loops import loop_pairs
from krakbus.validation.shared import segment_increments


def waiting_time(headways):
    h = np.asarray(headways, dtype=float)
    if not len(h) or not np.isfinite(h).all() or np.any(h < 0) or h.mean() <= 0:
        return np.nan
    return float(np.mean(h * h) / (2 * h.mean()))


def correlation(a, b, min_n):
    pair = pd.DataFrame({"a": a, "b": b}).replace([np.inf, -np.inf], np.nan).dropna()
    if len(pair) < min_n or pair.a.std() == 0 or pair.b.std() == 0:
        return np.nan
    return float(pair.a.corr(pair.b))


def score_replication(events, plan, settings):
    if events.duplicated(KEY).any() or plan.duplicated(KEY).any():
        raise ValueError("duplikaty wsparcia")
    if set(map(tuple, events[KEY].to_numpy())) != set(map(tuple, plan[KEY].to_numpy())):
        raise ValueError("niekompletne wsparcie zdarzeń")
    if (
        events[["variant", "replication", "service_date"]].drop_duplicates().shape[0]
        != 1
    ):
        raise ValueError("wymagana jedna realizacja")
    labels = events.iloc[0][["service_date", "replication", "variant"]].to_dict()
    values = events[KEY + ["arr_delay_s", "dep_delay_s", "vehicle_id"]]
    merged = plan.merge(values, on=KEY, validate="one_to_one")
    if not np.isfinite(merged[["arr_delay_s", "dep_delay_s"]].to_numpy()).all():
        raise ValueError("nieskończone/brakujące opóźnienia")
    in_window = plan.arr_s.ge(settings.analysis_start_s) & plan.arr_s.lt(
        settings.analysis_end_s
    )
    window_plan = plan.loc[in_window].copy()
    pairs = headway_pairs(
        window_plan,
        values,
        min_headway_s=settings.min_headway_s,
        max_headway_s=settings.max_headway_s,
    )
    loops = loop_pairs(plan, values)
    records = []

    def add(route, metric, value, n, unit="s", *, position_bin=-1, other_route=""):
        ok = n >= settings.min_n and np.isfinite(value)
        records.append(
            dict(
                **labels,
                route_id=str(route),
                other_route=str(other_route),
                position_bin=position_bin,
                metric=metric,
                value=float(value) if ok else np.nan,
                n=int(n),
                unit=unit,
                status="ok" if ok else "insufficient_or_constant",
            )
        )

    for route, rows in merged.groupby("route_id", sort=True):
        delay = rows.loc[
            rows.arr_s.ge(settings.analysis_start_s)
            & rows.arr_s.lt(settings.analysis_end_s),
            "arr_delay_s",
        ]
        add(route, "delay_median_s", delay.median(), len(delay))
        add(route, "delay_p90_s", delay.quantile(0.9), len(delay))
        h = pairs.loc[pairs.route_id.eq(route)].copy()
        add(route, "sigma_e_s", h.error_s.std(), len(h))
        h["position_bin"] = (
            (h.position * settings.position_bins)
            .astype(int)
            .clip(upper=settings.position_bins - 1)
        )
        for bin_id in range(settings.position_bins):
            part = h.loc[h.position_bin.eq(bin_id)]
            add(
                route,
                "sigma_e_position_s",
                part.error_s.std(),
                len(part),
                position_bin=bin_id,
            )
        route_loops = loops.loc[loops.route_id.eq(route)]
        add(
            route,
            "loop_absorption_s",
            route_loops.absorption_s.median(),
            len(route_loops),
        )
        add(
            route,
            "loop_transfer_r",
            correlation(
                route_loops.end_delay_s, route_loops.dep_delay_s, settings.min_n
            ),
            len(route_loops),
            "correlation",
        )
        gaps = []
        # W uses actual order, including overtaking. Both ends must lie in the common time window.
        for _, stop in rows.groupby(["direction_id", "stop_id"], sort=True):
            actual = (stop.arr_s + stop.arr_delay_s).sort_values()
            actual = actual.loc[
                actual.ge(settings.analysis_start_s)
                & actual.lt(settings.analysis_end_s)
            ]
            gaps.extend(actual.diff().dropna().tolist())
        add(route, "waiting_s", waiting_time(gaps), len(gaps))

    inc = segment_increments(plan, events)
    cells = pd.DataFrame()
    if not inc.empty:
        inc = inc.loc[
            inc.dep_s.ge(settings.analysis_start_s)
            & inc.dep_s.lt(settings.analysis_end_s)
        ].copy()
        inc["window"] = (inc.dep_s // settings.window_s).astype(int)
        inc["center"] = inc.groupby(
            ["route_id", "stop_id", "to_stop"]
        ).increment_s.transform("median")
        inc["residual"] = inc.increment_s - inc.center
        cells = (
            inc.groupby(["stop_id", "to_stop", "window", "route_id"])
            .residual.mean()
            .unstack("route_id")
        )
    for a, b in combinations(sorted(merged.route_id.unique()), 2):
        if a in cells and b in cells:
            common = cells[[a, b]].dropna()
            value = correlation(common[a], common[b], settings.min_n)
            n = len(common)
        else:
            value, n = np.nan, 0
        add(a, "shared_increment_r", value, n, "correlation", other_route=b)
    return pd.DataFrame(records)
