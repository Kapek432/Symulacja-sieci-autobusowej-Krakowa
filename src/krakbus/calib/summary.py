"""Wspólne S dla obserwacji i symulacji na ustalonym wsparciu obserwacji."""

from dataclasses import dataclass, field
from itertools import combinations

import numpy as np
import pandas as pd

KEY = ["service_date", "trip_id", "stop_sequence"]


@dataclass(frozen=True)
class Settings:
    periods: dict[str, tuple[int, int]] = field(default_factory=dict)
    quantiles: tuple[float, ...] = (0.1, 0.5, 0.9, 0.95)
    reserve_bins_s: tuple[float, ...] = (0, 600, 1200, 2400)
    ontime_tolerance_s: float = 60
    min_n: int = 10
    u_window_s: int = 900
    u_min_pairs: int = 5

    def __post_init__(self):
        if self.min_n < 1 or self.u_min_pairs < 2 or self.u_window_s <= 0:
            raise ValueError("niepoprawne progi liczebności/okna")
        if sorted(set(self.reserve_bins_s)) != list(self.reserve_bins_s):
            raise ValueError("granice zapasu muszą być rosnące i unikalne")
        if any(not 0 <= q <= 1 for q in self.quantiles):
            raise ValueError("kwantyle poza [0, 1]")


@dataclass
class Support:
    observed: pd.DataFrame
    segments: pd.DataFrame
    loops: pd.DataFrame
    settings: Settings
    coverage: dict


def normalize(events: pd.DataFrame, source: str) -> tuple[pd.DataFrame, int]:
    """Pierwszy dobry przyjazd i ostatni dobry odjazd; sim nie ma filtrów jakości."""
    if source not in ("obs", "sim"):
        raise ValueError("source: obs lub sim")
    e = events.copy()
    e["trip_id"] = e.trip_id.astype(str)
    e["service_date"] = e.service_date.astype(str)
    groups = ["service_date", "trip_id"]
    ambiguous = e.groupby(groups).vehicle_id.nunique(dropna=False).gt(1)
    bad = ambiguous[ambiguous].index
    e = e.loc[~pd.MultiIndex.from_frame(e[groups]).isin(bad)]
    if source == "sim" and e.duplicated(KEY).any():
        raise ValueError("duplikaty klucza symulacji")
    base = e[KEY].drop_duplicates().set_index(KEY).sort_index()
    for kind, keep in [("arr", "first"), ("dep", "last")]:
        good = e[f"{kind}_good"].fillna(False) if source == "obs" else True
        values = e.loc[np.isfinite(e[f"{kind}_delay_s"]) & good]
        values = values.sort_values([f"{kind}_ts", f"{kind}_delay_s"])
        values = values.drop_duplicates(KEY, keep=keep).set_index(KEY)
        base[f"{kind}_delay_s"] = values[f"{kind}_delay_s"]
    vehicles = e.drop_duplicates(KEY).set_index(KEY).vehicle_id
    base["vehicle_id"] = vehicles
    return base.reset_index(), len(bad)


def _period(seconds: float, settings: Settings) -> str:
    hour = (seconds % 86400) / 3600
    for name, (start, end) in settings.periods.items():
        if start <= hour < end:
            return name
    return "poza"


def prepare_support(
    events: pd.DataFrame,
    plan: pd.DataFrame,
    chains: pd.DataFrame,
    settings: Settings,
    routes: list[str] | None = None,
) -> Support:
    """Plan to stop_times Network połączone z route_id/prev_trip i service_date.

    Wsparcie pętli wymaga obserwowanego follows_block, zgodności z planem i pojazdu.
    Poprzednik spoza zakresu jest warunkiem brzegowym, więc nie jest cechą objective.
    """
    obs, ambiguous = normalize(events, "obs")
    p = plan.copy()
    p["trip_id"] = p.trip_id.astype(str)
    p["route_id"] = p.route_id.astype(str)
    p = p.sort_values(KEY)
    if p.duplicated(KEY).any():
        raise ValueError("niejednoznaczny rozkład")
    if routes is not None:
        p = p[p.route_id.isin(routes)]
    merged = p.merge(obs, on=KEY, how="left", validate="one_to_one")
    merged["period"] = merged.dep_s.map(lambda t: _period(t, settings))
    # shift w rozkładzie, nigdy w tabeli dostępnych obserwacji
    nxt = merged.groupby(["service_date", "trip_id"], sort=False).shift(-1)
    seg = merged[KEY + ["route_id", "stop_id", "dep_s", "period"]].copy()
    seg["next_sequence"] = nxt.stop_sequence
    seg["to_stop"] = nxt.stop_id
    good = np.isfinite(merged.dep_delay_s) & np.isfinite(nxt.arr_delay_s)
    seg = seg.loc[good].copy()
    seg["next_sequence"] = seg.next_sequence.astype(int)
    seg["window"] = (seg.dep_s // settings.u_window_s).astype(int)
    bounds = merged.groupby(["service_date", "trip_id"], sort=False)
    first, last = bounds.head(1), bounds.tail(1)
    ends = last[KEY + ["arr_delay_s", "vehicle_id", "arr_s"]].rename(
        columns={"stop_sequence": "end_sequence", "vehicle_id": "end_vehicle"}
    )
    starts = first[
        KEY + ["dep_delay_s", "vehicle_id", "dep_s", "prev_trip", "route_id"]
    ]
    starts = starts.rename(
        columns={
            "trip_id": "next_trip_id",
            "stop_sequence": "start_sequence",
            "vehicle_id": "start_vehicle",
        }
    )
    c = chains.loc[
        chains.follows_block.fillna(False), ["service_date", "trip_id", "next_trip_id"]
    ].drop_duplicates()
    loops = c.merge(ends, on=["service_date", "trip_id"]).merge(
        starts, on=["service_date", "next_trip_id"]
    )
    loops = loops.loc[
        loops.prev_trip.eq(loops.trip_id)
        & loops.end_vehicle.eq(loops.start_vehicle)
        & np.isfinite(loops.arr_delay_s)
        & np.isfinite(loops.dep_delay_s)
    ].copy()
    loops["reserve_s"] = loops.dep_s - loops.arr_s
    loops = loops.loc[loops.reserve_s.ge(0)]
    loops["bin"] = (
        np.searchsorted(settings.reserve_bins_s, loops.reserve_s, side="right") - 1
    )
    loop_cols = [
        "service_date",
        "trip_id",
        "next_trip_id",
        "end_sequence",
        "start_sequence",
        "route_id",
        "reserve_s",
        "bin",
    ]
    loops = (
        loops[loop_cols].sort_values(["service_date", "trip_id"]).reset_index(drop=True)
    )
    if loops.duplicated(["service_date", "trip_id"]).any():
        raise ValueError("niejednoznaczne pary łańcucha")
    coverage = {
        "ambiguous_trips": ambiguous,
        "segments": len(seg),
        "loops": len(loops),
        "chains_rejected": len(c) - len(loops),
        "days": int(p.service_date.nunique()),
    }
    return Support(obs, seg.reset_index(drop=True), loops, settings, coverage)


def _values(
    e: pd.DataFrame, rows: pd.DataFrame, trip: str, seq: str, kind: str
) -> np.ndarray:
    index = pd.MultiIndex.from_arrays(
        [rows.service_date, rows[trip], rows[seq]], names=KEY
    )
    values = e[f"{kind}_delay_s"].reindex(index).to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError("kandydat utracił wymagane wsparcie obserwacji")
    return values


def _corr(x, y, minimum):
    if len(x) < minimum or np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    return float(np.corrcoef(x, y)[0, 1])


def summarize(events: pd.DataFrame, support: Support, *, source: str) -> pd.DataFrame:
    """Stałe klucze i n; niedostateczne wsparcie/zerowa wariancja → NaN, nie zero."""
    e, _ = normalize(events, source)
    return summarize_canonical(e, support)


def summarize_canonical(events: pd.DataFrame, support: Support) -> pd.DataFrame:
    """S z już znormalizowanych zdarzeń; również do bootstrapu całych dni."""
    if events.duplicated(KEY).any():
        raise ValueError("duplikaty kanonicznych zdarzeń")
    e = events.set_index(KEY)
    cfg = support.settings
    seg, loops = support.segments.copy(), support.loops.copy()
    seg["value"] = _values(e, seg, "trip_id", "next_sequence", "arr") - _values(
        e, seg, "trip_id", "stop_sequence", "dep"
    )
    loops["end"] = _values(e, loops, "trip_id", "end_sequence", "arr")
    loops["start"] = _values(e, loops, "next_trip_id", "start_sequence", "dep")
    records = []

    def add(key, value, n, days, unit):
        records.append(
            {
                "feature": key,
                "value": value,
                "n": int(n),
                "n_days": int(days),
                "unit": unit,
            }
        )

    for (route, period), g in seg.groupby(["route_id", "period"], sort=True):
        for q in cfg.quantiles:
            val = g.value.quantile(q) if len(g) >= cfg.min_n else np.nan
            add(
                f"segment/{route}/{period}/q{q:g}",
                val,
                len(g),
                g.service_date.nunique(),
                "s",
            )
    for (route, bin_id), g in loops.groupby(["route_id", "bin"], sort=True):
        gain = (g.end - g.start).median() if len(g) >= cfg.min_n else np.nan
        ontime = (
            g.start.abs().le(cfg.ontime_tolerance_s).mean()
            if len(g) >= cfg.min_n
            else np.nan
        )
        add(
            f"loop/{route}/{bin_id}/absorption",
            gain,
            len(g),
            g.service_date.nunique(),
            "s",
        )
        add(
            f"loop/{route}/{bin_id}/ontime",
            ontime,
            len(g),
            g.service_date.nunique(),
            "fraction",
        )
    for route, g in loops.groupby("route_id", sort=True):
        add(
            f"chain/{route}/correlation",
            _corr(g.end, g.start, max(2, cfg.min_n)),
            len(g),
            g.service_date.nunique(),
            "correlation",
        )
    if not seg.empty:

        def cells_for(values):
            frame = seg.copy()
            frame["value"] = values
            med = frame.groupby(
                ["route_id", "stop_id", "to_stop", "period"]
            ).value.transform("median")
            frame["residual"] = frame.value - med
            return (
                frame.groupby(
                    ["service_date", "stop_id", "to_stop", "window", "route_id"]
                )["residual"]
                .mean()
                .unstack("route_id")
            )

        cells = cells_for(seg.value.to_numpy())
        observed = support.observed.set_index(KEY)
        obs_values = _values(
            observed, seg, "trip_id", "next_sequence", "arr"
        ) - _values(observed, seg, "trip_id", "stop_sequence", "dep")
        obs_cells = cells_for(obs_values)
        for a, b in combinations(sorted(cells.columns), 2):
            pairs = obs_cells[[a, b]].dropna()
            daily, n = [], 0
            for _, reference in pairs.groupby(level="service_date"):
                if not np.isfinite(_corr(reference[a], reference[b], cfg.u_min_pairs)):
                    continue
                candidate = cells.loc[reference.index, [a, b]]
                daily.append(_corr(candidate[a], candidate[b], cfg.u_min_pairs))
                n += len(reference)
            # np.mean propaguje NaN z dowolnego aktywnego dnia; żadnego cichego pomijania.
            add(
                f"u/{a}/{b}/correlation",
                np.mean(daily) if daily else np.nan,
                n,
                len(daily),
                "correlation",
            )
    return (
        pd.DataFrame(records, columns=["feature", "value", "n", "n_days", "unit"])
        .set_index("feature")
        .sort_index()
    )
