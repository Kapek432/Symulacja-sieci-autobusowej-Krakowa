"""Miary przyjazdów, koszt postoju i stałe regiony względem punktów kontroli."""

import numpy as np
import pandas as pd

from krakbus.calib.loo_metrics import headway_pairs
from krakbus.scenarios.metrics import score_replication, waiting_time
from krakbus.scenarios.protocol import MetricSettings
from krakbus.sim.holding import HoldPoint
from krakbus.sim.network import Network

KEY = ["service_date", "trip_id", "stop_sequence"]


def prepare_regions(
    net: Network, points: tuple[HoldPoint, ...], depth: int = 3
) -> pd.DataFrame:
    """Utrwala wizyty kontrolne i kolejne pozycje przystanków bez wyników DES.

    Args:
        net: Sieć jednego dnia.
        points: Jednoznaczne słupki kontroli z linią i kierunkiem.
        depth: Maksymalna liczba kolejnych przystanków, dodatnia.

    Returns:
        Membership scope_id/trip_id/stop_sequence z datą, linią, kierunkiem,
        nazwą punktu i n_available. Krótki wzorzec nie tworzy fikcyjnych wizyt.

    Raises:
        ValueError: Niepoprawna głębokość lub wielokrotna wizyta punktu w kursie.
    """
    if type(depth) is not int or depth < 1:
        raise ValueError("niepoprawna głębokość regionu")
    records = []
    for point in points:
        selected = net.trips.loc[
            net.trips.route_id.astype(str).eq(point.route_id)
            & net.trips.direction_id.astype(str).eq(point.direction_id)
        ]
        for tid in selected.index:
            rows = (
                net.stop_times.loc[net.stop_times.trip_id.eq(tid)]
                .sort_values("stop_sequence")
                .reset_index(drop=True)
            )
            positions = np.flatnonzero(rows.stop_id.astype(str).eq(point.stop_id))
            if len(positions) > 1:
                raise ValueError("powtórzony punkt kontroli w regionach")
            n_available = (
                min(depth, len(rows) - 1 - positions[0]) if len(positions) else 0
            )
            for i, row in rows.iterrows():
                scopes = [f"direction:{point.direction_id}"]
                if len(positions):
                    offset = i - positions[0]
                    if offset == 0:
                        scopes.append(f"control:{point.direction_id}:{point.stop_id}")
                    elif 1 <= offset <= depth:
                        scopes.append(
                            f"downstream:{point.direction_id}:{point.stop_id}:{offset}"
                        )
                for scope in scopes:
                    records.append(
                        {
                            "scope_id": scope,
                            "service_date": net.service_date,
                            "trip_id": tid,
                            "stop_sequence": int(row.stop_sequence),
                            "route_id": point.route_id,
                            "direction_id": point.direction_id,
                            "stop_id": str(row.stop_id),
                            "control_stop_id": point.stop_id,
                            "n_available": n_available,
                        }
                    )
    return pd.DataFrame(
        records,
        columns=[
            "scope_id",
            *KEY,
            "route_id",
            "direction_id",
            "stop_id",
            "control_stop_id",
            "n_available",
        ],
    ).drop_duplicates(["scope_id", *KEY])


def _record(
    labels, route, scope, metric, value, n, settings, unit="s", *, structural=False
):
    ok = n >= (1 if structural else settings.min_n) and np.isfinite(value)
    return {
        **labels,
        "route_id": str(route),
        "other_route": "",
        "position_bin": -1,
        "scope_id": scope,
        "metric": metric,
        "unit": unit,
        "value": float(value) if ok else np.nan,
        "n": int(n),
        "status": "ok" if ok else "insufficient_or_constant",
    }


def score_operational(
    events: pd.DataFrame,
    plan: pd.DataFrame,
    regions: pd.DataFrame,
    decisions: pd.DataFrame,
    settings: MetricSettings,
) -> pd.DataFrame:
    """Ocenia pełny plan i regiony bez mylenia przyjazdu z holdingowym odjazdem.

    Args:
        events: Jedna realizacja z kompletem kluczy i oddzielnymi czasami.
        plan: Pełny plan zakresu, potrzebny także do prawdziwych pętli.
        regions: Stała unia membership ze wszystkich dni, także bez wsparcia dziś.
        decisions: Decyzje tej realizacji; pusta tabela oznacza zerowy holding.
        settings: Okno [start,end), progi wsparcia i rozkładowych odstępów.

    Returns:
        Długa tabela miar z scope_id, liczebnościami i jawnymi NaN. Czasy [s]
        pojazdu nie są ważone popytem. Kursy bez holdingu mają koszt zero.
    """
    standard = score_replication(events, plan, settings)
    standard["scope_id"] = "route:" + standard.route_id.astype(str)
    labels = events.iloc[0][["service_date", "replication", "variant"]].to_dict()
    merged = plan.merge(
        events[KEY + ["arr_delay_s", "dep_delay_s", "vehicle_id", "arr_ts", "dep_ts"]],
        on=KEY,
        validate="one_to_one",
    )
    records = []
    for scope, membership in regions.groupby("scope_id", sort=True):
        membership = membership.loc[membership.service_date.eq(labels["service_date"])]
        selected = merged.merge(
            membership[KEY].drop_duplicates(), on=KEY, validate="one_to_one"
        )
        route = str(regions.loc[regions.scope_id.eq(scope), "route_id"].iloc[0])
        delay = selected.loc[
            selected.arr_s.between(
                settings.analysis_start_s, settings.analysis_end_s, inclusive="left"
            ),
            "arr_delay_s",
        ]
        for metric, value in [
            ("delay_median_s", delay.median()),
            ("delay_p90_s", delay.quantile(0.9)),
        ]:
            records.append(
                _record(labels, route, scope, metric, value, len(delay), settings)
            )
        pairs = headway_pairs(
            plan.merge(
                membership[KEY].drop_duplicates(), on=KEY, validate="one_to_one"
            ).loc[
                lambda f: f.arr_s.between(
                    settings.analysis_start_s, settings.analysis_end_s, inclusive="left"
                )
            ],
            events,
            min_headway_s=settings.min_headway_s,
            max_headway_s=settings.max_headway_s,
        )
        records.append(
            _record(
                labels,
                route,
                scope,
                "sigma_e_s",
                pairs.error_s.std(),
                len(pairs),
                settings,
            )
        )
        gaps = []
        for _, stop in selected.groupby(["direction_id", "stop_id"]):
            actual = (stop.arr_s + stop.arr_delay_s).sort_values()
            actual = actual.loc[
                actual.between(
                    settings.analysis_start_s, settings.analysis_end_s, inclusive="left"
                )
            ]
            gaps.extend(actual.diff().dropna().tolist())
        records.append(
            _record(
                labels,
                route,
                scope,
                "waiting_s",
                waiting_time(gaps),
                len(gaps),
                settings,
            )
        )
        records.append(
            _record(
                labels,
                route,
                scope,
                "waiting_covered_s",
                sum(gaps),
                len(gaps),
                settings,
            )
        )
    for route, rows in merged.groupby("route_id", sort=True):
        trip_groups = rows.sort_values("stop_sequence").groupby("trip_id", sort=False)
        first, last = trip_groups.first(), trip_groups.last()
        duration = last.arr_ts - first.dep_ts
        local = (
            decisions.loc[decisions.route_id.astype(str).eq(str(route))]
            if len(decisions)
            else decisions
        )
        hold = (
            local.groupby("trip_id").hold_s.sum().reindex(first.index, fill_value=0.0)
            if len(local)
            else pd.Series(0.0, index=first.index)
        )
        # Koszt dotyczy całego kompletnego planu, także gdy holding ma wartość0;
        # próg par odstępów nie może zamieniać znanego zera w brak wyniku.
        costs = [
            ("hold_total_s", hold.sum(), "s"),
            ("hold_trip_median_s", hold.median(), "s"),
            ("hold_trip_p90_s", hold.quantile(0.9), "s"),
            (
                "hold_active_decisions",
                int(local.hold_s.gt(0).sum()) if len(local) else 0,
                "count",
            ),
            ("hold_visit_count", len(local), "count"),
            ("trip_duration_median_s", duration.median(), "s"),
            ("trip_duration_p90_s", duration.quantile(0.9), "s"),
        ]
        for metric, value, unit in costs:
            records.append(
                _record(
                    labels,
                    route,
                    f"route:{route}",
                    metric,
                    value,
                    len(first),
                    settings,
                    unit,
                    structural=True,
                )
            )
        successors = first.loc[first.prev_trip.isin(first.index), "dep_delay_s"]
        records.append(
            _record(
                labels,
                route,
                f"route:{route}",
                "next_start_delay_mean_s",
                successors.mean(),
                len(successors),
                settings,
            )
        )
    return pd.concat([standard, pd.DataFrame(records)], ignore_index=True)


def score_chronology(
    diagnostics: pd.DataFrame, plan: pd.DataFrame, settings: MetricSettings
) -> pd.DataFrame:
    """Wyznacza czas jazdy i częstość technicznego minimum na stałej masce.

    Args:
        diagnostics: Audyt jednej realizacji z travel_s, floor_active i etykietami.
        plan: Pełny plan z route_id i kluczem zdarzeń.
        settings: Minimalna liczebność miary.

    Returns:
        Miary czasu jazdy [s] i udział minimum, osobno na masce priorytetu
        i poza nią, jeśli maska istnieje. Terminal bez odcinka jest pomijany.
    """
    labels = diagnostics.iloc[0][["service_date", "replication", "variant"]].to_dict()
    table = diagnostics.merge(plan[KEY + ["route_id"]], on=KEY, validate="one_to_one")
    table = table.loc[table.travel_s.notna()]
    records = []
    for route, rows in table.groupby("route_id"):
        groups = [(f"route:{route}", rows)]
        if "priority_eligible" in rows:
            groups.extend(
                [
                    ("priority:exposed", rows.loc[rows.priority_eligible]),
                    ("priority:other", rows.loc[~rows.priority_eligible]),
                ]
            )
        for scope, part in groups:
            for metric, value, unit in [
                ("segment_travel_mean_s", part.travel_s.mean(), "s"),
                ("segment_travel_p90_s", part.travel_s.quantile(0.9), "s"),
                ("minimum_travel_fraction", part.floor_active.mean(), "fraction"),
            ]:
                records.append(
                    _record(
                        labels, route, scope, metric, value, len(part), settings, unit
                    )
                )
    return pd.DataFrame(records)
