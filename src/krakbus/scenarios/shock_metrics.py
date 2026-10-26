"""Sparowany zasięg zakłócenia i wygasanie; bez mylenia cenzury z powrotem."""

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY
from krakbus.scenarios.shocks import shock_geometry


def recovery(profile, end_s, horizon_s, settings, *, min_n):
    """Szuka potwierdzonego powrotu poniżej progu po ostatnim przekroczeniu.

    Wymaga kolejnych dostatecznie licznych okien bez późniejszego zaobserwowanego
    odbicia. Brak potwierdzenia jest cenzurą prawostronną, a nie czasem powrotu.

    Args:
        profile: Ramka bin_start_s, n i mean_extra_s, z czasami w sekundach.
        end_s: Koniec zakłócenia w sekundach doby.
        horizon_s: Koniec obserwacji w sekundach doby.
        settings: Próg przyrostu [s], szerokość i wymagana liczba kolejnych okien.
        min_n: Minimalna liczba zdarzeń w oknie.

    Returns:
        Słownik time_s, restricted_s i censored. Dla cenzury time_s=NaN,
        restricted_s to horizon_s-end_s, a censored=1.
    """
    consecutive = 0
    start = None
    # A later observed rebound invalidates an earlier quiet stretch.
    later_high = profile.loc[
        profile.n.ge(min_n) & profile.mean_extra_s.gt(settings.recovery_threshold_s),
        "bin_start_s",
    ]
    last_high = later_high.max() if len(later_high) else -np.inf
    previous = None
    for row in profile.sort_values("bin_start_s").itertuples():
        if previous is not None and row.bin_start_s != previous + settings.bin_s:
            consecutive = 0
        previous = row.bin_start_s
        quiet = (
            row.bin_start_s > last_high
            and row.n >= min_n
            and np.isfinite(row.mean_extra_s)
            and row.mean_extra_s <= settings.recovery_threshold_s
        )
        if quiet:
            if consecutive == 0:
                start = row.bin_start_s
            consecutive += 1
            if consecutive >= settings.recovery_bins:
                elapsed = float(start - end_s)
                return {"time_s": elapsed, "restricted_s": elapsed, "censored": 0}
        else:
            consecutive = 0
    return {"time_s": np.nan, "restricted_s": float(horizon_s - end_s), "censored": 1}


def descendants(trips, roots):
    """Wyznacza kursy osiągalne przez kolejne relacje poprzednik-następca.

    Args:
        trips: Ramka indeksowana identyfikatorem kursu z kolumną prev_trip.
        roots: Identyfikatory kursów źródłowych.

    Returns:
        Zbiór źródeł i wszystkich osiągalnych następców; odwiedzone kursy nie są
        przetwarzane ponownie.
    """
    reached = set(roots)
    children = {}
    for trip, parent in trips.prev_trip.items():
        if pd.notna(parent):
            children.setdefault(parent, []).append(trip)
    todo = list(roots)
    while todo:
        for child in children.get(todo.pop(), []):
            if child not in reached:
                reached.add(child)
                todo.append(child)
    return reached


def score_impact_pair(events, plan, protocol):
    """Porównuje skutki lokalnego zakłócenia z baseline w jednej parze realizacji.

    Osiągalność wyznaczają następstwa w blokach, a ekspozycję rozkładowe czasy.
    Macierz linia źródłowa-linia docelowa zawiera nakładające się zbiory osiągalności.

    Args:
        events: Zdarzenia wszystkich wariantów jednego dnia i replikacji z arr_delay_s
            [s].
        plan: Wspólny plan z kluczem KEY, geometrią i prev_trip.
        protocol: Warianty zakłóceń, zakres linii i ustawienia zasięgu oraz powrotu.

    Returns:
        Para długiej tabeli metryk skutków oraz profili czasowych mean_extra_s i n.
        Przy braku zakłóceń zwraca dwie puste ramki.

    Raises:
        ValueError: Brak bezpośredniej ekspozycji, duplikaty lub niekompletne pary
            zdarzeń.
    """
    shocks = next((v.shocks for v in protocol.variants if v.shocks), ())
    if not shocks:
        return pd.DataFrame(), pd.DataFrame()
    start_s, end_s = min(s.start_s for s in shocks), max(s.end_s for s in shocks)
    horizon = protocol.metrics.analysis_end_s
    trips = plan.groupby("trip_id", sort=False).first()[["route_id", "prev_trip"]]
    direct = set(shock_geometry(plan, shocks).trip_id)
    if not direct:
        raise ValueError("brak bezpośrednio eksponowanych kursów w planie")
    reachable = descendants(trips, direct)
    route_trips = {
        route: set(trips.index[trips.route_id.astype(str).eq(route)].tolist())
        for route in protocol.routes
    }
    origin_reach = {
        route: descendants(trips, selected & direct)
        for route, selected in route_trips.items()
    }
    base = events.loc[events.variant.eq("baseline"), KEY + ["arr_delay_s"]].rename(
        columns={"arr_delay_s": "baseline_s"}
    )
    if base.duplicated(KEY).any():
        raise ValueError("duplikaty baseline S2")
    rows, profile_rows = [], []
    full_bins = np.arange(
        end_s, horizon - protocol.impact.bin_s + 1, protocol.impact.bin_s
    )
    for variant, ev in events.groupby("variant", sort=True):
        if ev.duplicated(KEY).any() or len(ev) != len(base):
            raise ValueError("niekompletna para S2")
        frame = plan.merge(
            ev[KEY + ["arr_delay_s"]], on=KEY, validate="one_to_one"
        ).merge(base, on=KEY, validate="one_to_one")
        if len(frame) != len(plan):
            raise ValueError("niekompletne wsparcie S2")
        frame["extra_s"] = frame.arr_delay_s - frame.baseline_s
        frame = frame.loc[frame.arr_s.ge(start_s) & frame.arr_s.lt(horizon)].copy()
        labels = ev.iloc[0][["service_date", "replication"]].to_dict() | {
            "variant": variant
        }
        peaks = frame.groupby("trip_id").extra_s.max()
        affected = set(peaks.index[peaks.ge(protocol.impact.threshold_s)])
        for route in ("__network__",) + protocol.routes:
            local = (
                frame
                if route == "__network__"
                else frame.loc[frame.route_id.astype(str).eq(route)]
            )
            eligible = set(local.trip_id)
            hit = affected & eligible
            n = len(eligible)

            def add(
                metric,
                value,
                unit="courses",
                status="ok",
                other_route="",
                *,
                labels=labels,
                route=route,
                n=n,
            ):
                rows.append(
                    labels
                    | {
                        "route_id": route,
                        "other_route": other_route,
                        "position_bin": -1,
                        "metric": metric,
                        "value": float(value) if n else np.nan,
                        "n": n,
                        "unit": unit,
                        "status": status if n else "no_courses",
                    }
                )

            add("affected_courses", len(hit))
            add("affected_fraction", len(hit) / n if n else np.nan, "fraction")
            add("affected_lines", trips.loc[list(hit)].route_id.nunique(), "lines")
            add("direct_affected_courses", len(hit & direct))
            add("indirect_affected_courses", len(hit & (reachable - direct)))
            add("other_affected_courses", len(hit - reachable))
            add("max_extra_s", local.extra_s.max(), "s")
            add("mean_extra_s", local.extra_s.mean(), "s")
            scoped = local.loc[
                local.trip_id.isin(reachable) & local.arr_s.ge(end_s)
            ].copy()
            scoped["bin_start_s"] = (
                end_s
                + ((scoped.arr_s - end_s) // protocol.impact.bin_s).astype(int)
                * protocol.impact.bin_s
            )
            binned = (
                scoped.groupby("bin_start_s")
                .extra_s.agg(mean_extra_s="mean", n="size")
                .reindex(full_bins)
            )
            binned.index.name = "bin_start_s"
            binned["n"] = binned.n.fillna(0).astype(int)
            profile = binned.reset_index()
            profile_rows.append(profile.assign(**labels, route_id=route))
            if not eligible & reachable:
                rec = {"time_s": np.nan, "restricted_s": np.nan, "censored": np.nan}
                status = "not_exposed"
            elif len(local) and np.all(np.abs(local.extra_s.to_numpy()) <= 1e-9):
                rec = {"time_s": 0.0, "restricted_s": 0.0, "censored": 0.0}
                status = "unperturbed"
            else:
                rec = recovery(
                    profile,
                    end_s,
                    horizon,
                    protocol.impact,
                    min_n=protocol.metrics.min_n,
                )
                status = "right_censored" if rec["censored"] else "recovered"
            add("recovery_time_s", rec["time_s"], "s", status)
            add("recovery_restricted_s", rec["restricted_s"], "s", status)
            add("recovery_censored", rec["censored"], "fraction", status)
        # Fixed route × route grid. A target can have more than one directly exposed origin;
        # cells are overlapping reach sets, not a partition of the network count.
        observed_trips = set(peaks.index.tolist())
        eligible_counts = {
            route: len(observed_trips & selected)
            for route, selected in route_trips.items()
        }
        for source in protocol.routes:
            reached_hit = affected & origin_reach[source]
            for target in protocol.routes:
                rows.append(
                    labels
                    | {
                        "route_id": source,
                        "other_route": target,
                        "position_bin": -1,
                        "metric": "block_spread_courses",
                        "value": float(len(reached_hit & route_trips[target])),
                        "n": eligible_counts[target],
                        "unit": "courses",
                        "status": "ok",
                    }
                )
    return pd.DataFrame(rows), pd.concat(profile_rows, ignore_index=True)
