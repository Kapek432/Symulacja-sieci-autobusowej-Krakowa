"""Diagnostyka selekcji odstępów i postojów przez pokrycie statusem 1."""

from itertools import pairwise

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY, normalize

GROUP = ["service_date", "route_id", "direction_id", "stop_id"]


def coverage_visits(
    plan: pd.DataFrame,
    events: pd.DataFrame,
    reports: pd.DataFrame,
    *,
    day_start: float,
    start_s: int,
    end_s: int,
    window_s: int,
    headway_bins_s: list[int],
) -> pd.DataFrame:
    """Łączy pełny plan dnia z jakością zdarzeń i unikalnymi raportami GPS.

    Args:
        plan: Aktywne wizyty GTFS dnia: `service_date`, `trip_id`, `stop_sequence`,
            `stop_id`, `route_id`, `direction_id`, `arr_s`, `dep_s` w sekundach
            doby GTFS. Musi obejmować również nieobserwowane kursy i końce tras.
        events: Zdarzenia dnia z kluczami KEY, pojazdem, czasami, opóźnieniami
            i flagami `arr_good`/`dep_good`, zgodne z normalizacją kalibracji.
        reports: Raporty dnia z `vehicle_id`, `trip_id`, `current_stop_sequence`,
            `veh_ts` (sekundy epoki UTC) i `current_status`. Nie wymagają sortowania.
        day_start: Początek doby GTFS w sekundach epoki UTC.
        start_s: Włączony początek okna planu i raportów w sekundach doby GTFS.
        end_s: Wyłączony koniec okna w sekundach doby GTFS.
        window_s: Szerokość okna grupowania według planu w sekundach, od północy.
        headway_bins_s: Rosnące granice lewostronnie domkniętych koszyków sekund.

    Returns:
        Wewnętrzne, niepowtarzane wizyty w oknie; poprzednik pochodzi z pełnego
        planu przed wyłączeniami. `pair_eligible` oznacza parę dopuszczalną
        rozkładowo, `pair_observed` dwa dobre przyjazdy różnych pojazdów.
        `paired_headway_s` zachowuje znak przy zmianie kolejności; NaN oznacza
        brak pomiaru. `status1_share` ma mianownik wszystkich raportów wizyty.

    Raises:
        ValueError: Duplikaty kluczy planu, wiele dni lub niepoprawne granice okien.
    """
    if (
        not 0 <= start_s < end_s <= 86400
        or window_s <= 0
        or len(headway_bins_s) < 2
        or headway_bins_s[0] != 0
        or any(a >= b for a, b in pairwise(headway_bins_s))
    ):
        raise ValueError("niepoprawne granice okna lub odstępów")
    if plan.duplicated(KEY).any():
        raise ValueError("duplikaty kluczy planu")
    if plan.service_date.nunique() > 1:
        raise ValueError("wymagany plan jednego dnia")
    p = plan.copy().sort_values(KEY)
    bounds = p.groupby(["service_date", "trip_id"]).stop_sequence
    interior = p.stop_sequence.gt(bounds.transform("min")) & p.stop_sequence.lt(
        bounds.transform("max")
    )
    repeated = p.duplicated(["service_date", "trip_id", "stop_id"], keep=False)
    p["visit_eligible"] = interior & ~repeated & p.arr_s.ge(start_s) & p.arr_s.lt(end_s)
    p["tied"] = p.duplicated(GROUP + ["arr_s"], keep=False)
    p = p.sort_values(GROUP + ["arr_s", "trip_id", "stop_sequence"])
    g = p.groupby(GROUP, sort=False)
    for name in ["trip_id", "stop_sequence", "arr_s", "visit_eligible", "tied"]:
        p["prev_" + name] = g[name].shift(1)
    p["scheduled_headway_s"] = p.arr_s - p.prev_arr_s
    p["pair_eligible"] = (
        p.visit_eligible
        & p.prev_visit_eligible.eq(True)
        & ~p.tied
        & p.prev_tied.eq(False)
        & p.scheduled_headway_s.gt(0)
    )

    obs, _ = normalize(events, "obs")
    seen = events[KEY].drop_duplicates().assign(has_event=True)
    ambiguous = (
        events.groupby(["service_date", "trip_id"])
        .vehicle_id.nunique(dropna=False)
        .gt(1)
    )
    p = p.merge(obs, on=KEY, how="left", validate="one_to_one").merge(
        seen, on=KEY, how="left", validate="one_to_one"
    )
    p["has_event"] = p.has_event.fillna(False).astype(bool)
    p["ambiguous_vehicle"] = pd.MultiIndex.from_frame(
        p[["service_date", "trip_id"]]
    ).isin(ambiguous[ambiguous].index)
    for kind in ["arr", "dep"]:
        delay = p[f"{kind}_delay_s"].to_numpy(dtype=float, na_value=np.nan)
        p[f"{kind}_ts"] = day_start + p[f"{kind}_s"] + delay
    p["arrival_observed"] = np.isfinite(p.arr_ts) & p.vehicle_id.notna()
    p["departure_observed"] = np.isfinite(p.dep_ts) & p.vehicle_id.notna()
    dwell = p.dep_ts - p.arr_ts
    p["dwell_s"] = dwell.where(p.arrival_observed & p.departure_observed & dwell.ge(0))
    previous = p[KEY + ["arr_ts", "vehicle_id"]].rename(
        columns={
            "trip_id": "prev_trip_id",
            "stop_sequence": "prev_stop_sequence",
            "arr_ts": "prev_arr_ts",
            "vehicle_id": "prev_vehicle_id",
        }
    )
    p = p.merge(
        previous,
        on=["service_date", "prev_trip_id", "prev_stop_sequence"],
        how="left",
        validate="many_to_one",
    )
    p["pair_observed"] = (
        p.pair_eligible
        & p.arrival_observed
        & np.isfinite(p.prev_arr_ts)
        & p.prev_vehicle_id.notna()
        & p.vehicle_id.ne(p.prev_vehicle_id).fillna(False)
    )
    p["paired_headway_s"] = (p.arr_ts - p.prev_arr_ts).where(p.pair_observed)

    r = reports.dropna(
        subset=[
            "vehicle_id",
            "trip_id",
            "current_stop_sequence",
            "veh_ts",
            "current_status",
        ]
    ).drop_duplicates(["vehicle_id", "veh_ts"])
    r = r.loc[r.veh_ts.ge(day_start + start_s) & r.veh_ts.lt(day_start + end_s)]
    counts = (
        r.assign(status1=r.current_status.eq(1))
        .groupby(["trip_id", "current_stop_sequence"])
        .agg(n_reports=("veh_ts", "size"), n_status1=("status1", "sum"))
        .reset_index()
        .rename(columns={"current_stop_sequence": "stop_sequence"})
    )
    p = p.merge(
        counts, on=["trip_id", "stop_sequence"], how="left", validate="one_to_one"
    )
    for col in ["n_reports", "n_status1"]:
        p[col] = p[col].fillna(0).astype(int)
    p["status1_share"] = p.n_status1 / p.n_reports.replace(0, np.nan)
    p["time_bin_s"] = (p.arr_s // window_s).astype(int) * window_s
    labels = [f"{a}-{b}" for a, b in pairwise(headway_bins_s)]
    p["headway_bin"] = pd.cut(
        p.scheduled_headway_s.where(p.pair_eligible),
        bins=headway_bins_s,
        labels=labels,
        right=False,
    )
    p = p.loc[p.visit_eligible].sort_values(
        GROUP + ["arr_s", "trip_id", "stop_sequence"]
    )
    p["planned_order"] = p.groupby(GROUP, sort=False).cumcount()
    return p.reset_index(drop=True)


def observed_gaps(visits: pd.DataFrame) -> pd.DataFrame:
    """Mierzy odstępy dostępnych przyjazdów, wskazując pominięte wizyty planu.

    Args:
        visits: Wynik `coverage_visits`, z wewnętrznymi wizytami pełnego planu.

    Returns:
        Pary kolejnych dobrych przyjazdów na linii/kierunku/słupku. Odstęp jest
        w sekundach; `skipped_planned_visits` liczy nieobserwowane wewnętrzne
        wizyty pomiędzy nimi w kolejności planowej. Przy odwróconej kolejności
        lub przekroczeniu innej zaobserwowanej wizyty liczba ta pozostaje NaN;
        wyprzedzenie nie oznacza braku raportu. Para tego samego pojazdu jest
        wyłączona.
    """
    ordered = visits.sort_values(GROUP + ["planned_order"]).copy()
    ordered["missing_before"] = (
        (~ordered.arrival_observed).groupby([ordered[col] for col in GROUP]).cumsum()
    )
    d = ordered.loc[ordered.arrival_observed].sort_values(GROUP + ["arr_ts", "trip_id"])
    g = d.groupby(GROUP, sort=False)
    d = d.copy()
    for col in ["trip_id", "vehicle_id", "arr_ts", "planned_order", "missing_before"]:
        d["observed_prev_" + col] = g[col].shift(1)
    d["observed_headway_s"] = d.arr_ts - d.observed_prev_arr_ts
    skipped = d.planned_order - d.observed_prev_planned_order - 1
    missing = d.missing_before - d.observed_prev_missing_before
    # Sąsiednie przyjazdy mogą przeskoczyć pojazd, który przyjechał wcześniej.
    # Taki rozjazd kolejności wyłączamy z kohorty przypisywanej brakowi obserwacji.
    d["skipped_planned_visits"] = skipped.where(skipped.ge(0) & skipped.eq(missing))
    keep = d.observed_prev_vehicle_id.notna() & d.vehicle_id.ne(
        d.observed_prev_vehicle_id
    )
    return d.loc[keep].reset_index(drop=True)


def summarize_coverage(visits: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    """Agreguje liczniki raportów, dostępność par i długości postojów.

    Args:
        visits: Wynik `coverage_visits`, opcjonalnie zawężony do jednej kohorty.
        by: Kolumny grupowania, np. dzień, linia, okno i koszyk odstępu planowego.

    Returns:
        Tabela liczników, udziałów i median w sekundach. Mianownik pokrycia par
        to `n_pairs`, nie wszystkie wizyty. Udział statusu 1 jest ilorazem sum
        raportów, nie średnią udziałów wizyt. Brak mianownika daje NaN.
    """
    d = visits.assign(
        with_reports=visits.n_reports.gt(0),
        with_status1=visits.n_status1.gt(0),
        with_dwell=visits.dwell_s.notna(),
        reordered=visits.paired_headway_s.le(0),
        positive_headway=visits.paired_headway_s.where(visits.paired_headway_s.gt(0)),
    )
    result = (
        d.groupby(by, observed=True, dropna=False)
        .agg(
            n_visits=("trip_id", "size"),
            n_with_reports=("with_reports", "sum"),
            n_with_status1=("with_status1", "sum"),
            n_reports=("n_reports", "sum"),
            n_status1=("n_status1", "sum"),
            n_events=("has_event", "sum"),
            n_good_arrivals=("arrival_observed", "sum"),
            n_good_departures=("departure_observed", "sum"),
            n_good_dwells=("with_dwell", "sum"),
            n_ambiguous_visits=("ambiguous_vehicle", "sum"),
            n_pairs=("pair_eligible", "sum"),
            n_observed_pairs=("pair_observed", "sum"),
            n_reordered_pairs=("reordered", "sum"),
            median_scheduled_headway_s=("scheduled_headway_s", "median"),
            median_paired_headway_s=("positive_headway", "median"),
            median_dwell_s=("dwell_s", "median"),
        )
        .reset_index()
    )
    for name, numerator, denominator in [
        ("status1_share", "n_status1", "n_reports"),
        ("arrival_coverage", "n_good_arrivals", "n_visits"),
        ("pair_coverage", "n_observed_pairs", "n_pairs"),
        ("dwell_coverage", "n_good_dwells", "n_visits"),
    ]:
        result[name] = result[numerator] / result[denominator].replace(0, np.nan)
    return result
