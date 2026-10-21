"""Przestrzennie lokalny skok wspólnego u w oknach czasu rozkładowego."""

from dataclasses import replace

import numpy as np


def resolve_shocks(net, model, shocks):
    resolved = []
    n_windows = int(net.stop_times.dep_s.max() // model.u.window_s) + 1
    for shock in shocks:
        matches = net.segments.index[
            net.segments.from_stop.astype(str).eq(shock.from_stop)
            & net.segments.to_stop.astype(str).eq(shock.to_stop)
        ]
        if len(matches) != 1:
            raise ValueError("brak jednoznacznego odcinka zakłócenia w sieci dnia")
        if shock.start_s % model.u.window_s or shock.end_s % model.u.window_s:
            raise ValueError("zakłócenie wymaga granic okien u")
        if shock.end_s // model.u.window_s > n_windows:
            raise ValueError("okno zakłócenia poza siecią dnia")
        resolved.append(
            (
                int(matches[0]),
                shock.start_s // model.u.window_s,
                shock.end_s // model.u.window_s,
                shock.delay_s,
            )
        )
    return resolved


def apply_shocks(noise, net, model, shocks):
    if not shocks:
        return noise
    changed = noise.u.copy()
    for segment, start, end, delay in resolve_shocks(net, model, shocks):
        changed[segment, start:end] += delay
    return replace(noise, u=changed)


def shock_exposure(net, shocks):
    rows = net.stop_times
    mask = np.zeros(len(rows), dtype=bool)
    for shock in shocks:
        ids = net.segments.index[
            net.segments.from_stop.astype(str).eq(shock.from_stop)
            & net.segments.to_stop.astype(str).eq(shock.to_stop)
        ]
        mask |= (
            rows.seg_id.isin(ids).to_numpy()
            & rows.dep_s.ge(shock.start_s).to_numpy()
            & rows.dep_s.lt(shock.end_s).to_numpy()
        )
    return rows.loc[mask, ["trip_id", "stop_sequence", "dep_s"]].merge(
        net.trips[["route_id"]],
        left_on="trip_id",
        right_index=True,
        validate="many_to_one",
    )


def shock_geometry(plan, shocks):
    mask = np.zeros(len(plan), dtype=bool)
    for shock in shocks:
        mask |= (
            plan.stop_id.astype(str).eq(shock.from_stop)
            & plan.to_stop.astype(str).eq(shock.to_stop)
            & plan.dep_s.ge(shock.start_s)
            & plan.dep_s.lt(shock.end_s)
        ).to_numpy()
    return plan.loc[mask]
