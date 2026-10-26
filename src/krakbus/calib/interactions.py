"""Analiza obserwacyjna odstępów: efekty stałe i bootstrap całych dni.

Moduł nie jest zależnością silnika, objective ani aktywnych badań Optuny.
Wynik regresji nie jest sam w sobie estymacją przyczynowego wpływu autobusu.
"""

import numpy as np
import pandas as pd

KEY = ["service_date", "trip_id", "stop_sequence"]


def fixed_effect_slope(
    frame,
    outcome,
    predictor,
    effects,
    *,
    min_group_n,
    min_rows,
    bootstrap_replicates,
    seed,
):
    """Estymuje nachylenie po usunięciu efektów stałych i bootstrapuje całe dni.

    Efekty stałe obejmują datę, więc momenty po odjęciu średnich grupowych można sumować
    osobno dla dni. Przedział percentylowy pochodzi z bootstrapu całych dni; powtórne
    losowanie dnia nie łączy jego grup z innymi dniami.

    Args:
        frame: Tabela obserwacji regresji.
        outcome: Nazwa kolumny zmiennej objaśnianej.
        predictor: Nazwa kolumny predyktora.
        effects: Kolumny efektów stałych; muszą zawierać service_date.
        min_group_n: Minimalna liczba wierszy grupy efektów stałych.
        min_rows: Minimalna liczba wierszy potrzebna do estymacji.
        bootstrap_replicates: Liczba replik bootstrapu całych dni.
        seed: Nieujemny seed generatora losowego.

    Returns:
        Estymata nachylenia, percentylowy przedział bootstrapowy i diagnostyka wsparcia.

    Raises:
        ValueError: Niepoprawny projekt FE/bootstrapu dni; nieskończone momenty
            regresji.
    """
    if (
        "service_date" not in effects
        or min_group_n < 1
        or min_rows < 1
        or bootstrap_replicates < 2
        or type(seed) is not int
        or seed < 0
    ):
        raise ValueError("niepoprawny projekt FE/bootstrapu dni")
    columns = list(dict.fromkeys([*effects, predictor, outcome]))
    d = frame[columns].copy()
    valid = np.isfinite(d[[predictor, outcome]].to_numpy(float)).all(axis=1)
    valid &= d[effects].notna().all(axis=1).to_numpy()
    d = d.loc[valid].sort_values(columns)
    d = d.loc[
        d.groupby(effects, dropna=False)[outcome].transform("size").ge(min_group_n)
    ]
    result = {
        "n_input": len(frame),
        "n": len(d),
        "n_days": d.service_date.nunique(),
        "beta": None,
        "ci_low": None,
        "ci_high": None,
        "bootstrap_valid": 0,
        "status": "insufficient_rows",
    }
    if len(d) < min_rows:
        return result
    xd = d[predictor] - d.groupby(effects)[predictor].transform("mean")
    yd = d[outcome] - d.groupby(effects)[outcome].transform("mean")
    daily = (
        pd.DataFrame({"service_date": d.service_date, "xx": xd * xd, "xy": xd * yd})
        .groupby("service_date", sort=True)[["xx", "xy"]]
        .sum()
    )
    if not np.isfinite(daily.to_numpy(dtype=float)).all():
        raise ValueError("nieskończone momenty regresji")
    xx, xy = daily.xx.to_numpy(dtype=float), daily.xy.to_numpy(dtype=float)
    if xx.sum() <= 0:
        result["status"] = "no_within_variation"
        return result
    # Regresja bez wyrazu wolnego po usunięciu średnich grup: beta = suma(x*y)/suma(x*x).
    # Zerowa wariancja wewnątrz grup uniemożliwia identyfikację nachylenia.
    result["beta"] = float(xy.sum() / xx.sum())
    if len(daily) < 2:
        result["status"] = "single_day"
        return result
    # Losujemy dni jako klastry, zachowując zależności obserwacji w obrębie dnia.
    draws = np.random.default_rng(seed).integers(
        len(daily), size=(bootstrap_replicates, len(daily))
    )
    denom = xx[draws].sum(axis=1)
    good = denom > 0
    result["bootstrap_valid"] = int(good.sum())
    if not good.all():
        result["status"] = "undefined_bootstrap"
        return result
    slopes = xy[draws].sum(axis=1) / denom
    low, high = np.quantile(slopes, [0.025, 0.975])
    result.update(ci_low=float(low), ci_high=float(high), status="ok")
    return result


def actual_headways(canonical):
    """Wyznacza rzeczywiste odstępy do poprzedniego innego pojazdu.

    Poprzedni inny pojazd w rzeczywistym czasie, w trzech zakresach. route oznacza tę
    samą linię i kierunek, stop dowolną linię, other_route inną linię. Zakres
    analizowanych linii określa wywołujący przed tą funkcją. Remisy czasów są jawne
    (simultaneous), kolejność remisu deterministyczna.

    Args:
        canonical: Kanoniczne zdarzenia z unikalnymi kluczami dnia, kursu i przystanku.

    Returns:
        Odstępy w sekundach dla zakresów route, stop i other_route z flagą remisów.

    Raises:
        ValueError: Duplikaty kanonicznych zdarzeń; wymagane kompletne dane przyjazdu i
            tożsamość pojazdu.
    """
    columns = [*KEY, "stop_id", "vehicle_id", "route_id", "direction_id", "arr_ts"]
    d = canonical[columns].copy()
    if d.duplicated(KEY).any():
        raise ValueError("duplikaty kanonicznych zdarzeń")
    if d.isna().any().any() or not np.isfinite(d.arr_ts.to_numpy(float)).all():
        raise ValueError("wymagane kompletne dane przyjazdu i tożsamość pojazdu")
    d = d.sort_values(["service_date", "stop_id", "arr_ts", "trip_id", "stop_sequence"])
    rows = []
    for _, group in d.groupby(["service_date", "stop_id"], sort=False):
        last = {}
        for current in group.to_dict("records"):
            others = [v for k, v in last.items() if k != current["vehicle_id"]]
            for scope in ["route", "stop", "other_route"]:
                eligible = others
                if scope == "route":
                    eligible = [
                        v
                        for v in others
                        if v["route_id"] == current["route_id"]
                        and v["direction_id"] == current["direction_id"]
                    ]
                elif scope == "other_route":
                    eligible = [
                        v for v in others if v["route_id"] != current["route_id"]
                    ]
                prev = max(
                    eligible,
                    key=lambda v: (v["arr_ts"], v["trip_id"], v["stop_sequence"]),
                    default=None,
                )
                gap = current["arr_ts"] - prev["arr_ts"] if prev else np.nan
                rows.append(
                    {
                        **current,
                        "scope": scope,
                        "headway_s": gap,
                        "prev_trip_id": prev["trip_id"] if prev else None,
                        "prev_vehicle_id": prev["vehicle_id"] if prev else None,
                        "prev_route_id": prev["route_id"] if prev else None,
                        "simultaneous": bool(gap == 0),
                    }
                )
            last[current["vehicle_id"]] = current
    return pd.DataFrame(
        rows,
        columns=[
            *columns,
            "scope",
            "headway_s",
            "prev_trip_id",
            "prev_vehicle_id",
            "prev_route_id",
            "simultaneous",
        ],
    )


def headway_error_segments(plan, observed, *, min_s, max_s, error_clip_s, window_s):
    """Wyznacza błąd odstępu i jego przyrost na sąsiednich odcinkach GTFS.

    Błąd odstępu i jego zmiana na sąsiednim odcinku obu kursów GTFS. Poprzednik ustalany
    przed połączeniem z obserwacjami; brak autobusu nie przesuwa poprzednika na
    wcześniejszy kurs. Sąsiedztwo wynika z pozycji w GTFS, a nie różnicy wartości
    stop_sequence równej jeden.

    Args:
        plan: Rozkład GTFS z datą, kursem, linią i czasami w sekundach.
        observed: Utrwalone obserwacje na ustalonym wsparciu.
        min_s: Dolna granica odstępu rozkładowego w sekundach.
        max_s: Górna granica odstępu rozkładowego w sekundach.
        error_clip_s: Próg modułu błędu odstępu w sekundach.
        window_s: Szerokość okna agregacji w sekundach.

    Returns:
        Pary kursów z błędami odstępów po filtracji progów i zgodności odcinków.

    Raises:
        ValueError: Niepoprawne progi odstępów; duplikaty kluczy rozkładu/obserwacji.
    """
    if not 0 < min_s < max_s or error_clip_s <= 0 or window_s <= 0:
        raise ValueError("niepoprawne progi odstępów")
    if plan.duplicated(KEY).any() or observed.duplicated(KEY).any():
        raise ValueError("duplikaty kluczy rozkładu/obserwacji")
    p = (
        plan[KEY + ["route_id", "direction_id", "stop_id", "arr_s"]]
        .sort_values(KEY)
        .copy()
    )
    p["_position"] = p.groupby(["service_date", "trip_id"]).cumcount()
    # Powtarzający się słupek w tym samym kursie nie ma jednoznacznej pary.
    p = p.loc[~p.duplicated(["service_date", "trip_id", "stop_id"], keep=False)]
    p = p.sort_values(
        ["service_date", "route_id", "direction_id", "stop_id", "arr_s", "trip_id"]
    )
    g = p.groupby(["service_date", "route_id", "direction_id", "stop_id"], sort=False)
    for field in ["trip_id", "stop_sequence", "arr_s", "_position"]:
        p["prev_" + field] = g[field].shift(1)
    p["h_sched"] = p.arr_s - p.prev_arr_s
    p = p.loc[p.h_sched.between(min_s, max_s)].copy()
    identity = ["vehicle_id"] if "vehicle_id" in observed else []
    obs = observed[KEY + ["arr_ts"] + identity]
    p = p.merge(obs, on=KEY, how="left", validate="one_to_one")
    p = p.merge(
        obs.rename(
            columns={
                "trip_id": "prev_trip_id",
                "stop_sequence": "prev_stop_sequence",
                "arr_ts": "prev_arr_ts",
                "vehicle_id": "prev_vehicle_id",
            }
        ),
        on=["service_date", "prev_trip_id", "prev_stop_sequence"],
        how="left",
        validate="many_to_one",
    )
    p = p.loc[np.isfinite(p.arr_ts) & np.isfinite(p.prev_arr_ts)].copy()
    if identity:
        p = p.loc[
            p.vehicle_id.notna()
            & p.prev_vehicle_id.notna()
            & p.vehicle_id.ne(p.prev_vehicle_id)
        ].copy()
    p["e"] = p.arr_ts - p.prev_arr_ts - p.h_sched
    p = p.sort_values(["service_date", "trip_id", "prev_trip_id", "_position"])
    nxt = p.groupby(["service_date", "trip_id", "prev_trip_id"], sort=False).shift(-1)
    p["de"] = nxt.e - p.e
    p["window"] = (p.arr_s // window_s).astype(int)
    keep = nxt._position.eq(p._position + 1) & nxt.prev__position.eq(
        p.prev__position + 1
    )
    keep &= (
        p.e.abs().le(error_clip_s)
        & nxt.e.abs().le(error_clip_s)
        & p.de.abs().le(error_clip_s)
    )
    return p.loc[keep].reset_index(drop=True)


def interaction_analysis(canonical, plan, settings, routes):
    """Analizuje interakcje na jawnej kohorcie treningowej.

    Zamrożona kohorta treningowa: gamma FE, postój i kontrast krótkiego odstępu.
    Wykluczenie linii walidacyjnych następuje przed wyborem poprzedników. Zakres
    stop/other_route obejmuje wyłącznie zadeklarowaną kohortę; nie oznacza wszystkich
    autobusów miasta. Remisy przyjazdów nie wchodzą do FE.

    Args:
        canonical: Kanoniczne zdarzenia z unikalnymi kluczami dnia, kursu i przystanku.
        plan: Rozkład GTFS z datą, kursem, linią i czasami w sekundach.
        settings: Ustawienia statystyk lub eksperymentu dla danego etapu.
        routes: Identyfikatory wybranych linii.

    Returns:
        Słownik tabel regresji, odstępów, odcinków oraz diagnostyki pokrycia.

    Raises:
        ValueError: Pusta kohorta lub użycie linii walidacyjnej; niepoprawne przedziały
            odstępów/postoju.
    """
    routes = set(map(str, routes))
    if not routes or routes & set(map(str, settings["excluded_routes"])):
        raise ValueError("pusta kohorta lub użycie linii walidacyjnej")
    if not (
        0
        < settings["blocking_gap_s"]
        < settings["control_gap_min_s"]
        < settings["control_gap_max_s"]
        <= settings["headway_max_s"]
        and 0 < settings["short_headway_s"] < settings["headway_max_s"]
        and settings["dwell_max_s"] > 0
        and settings["window_s"] > 0
    ):
        raise ValueError("niepoprawne przedziały odstępów/postoju")
    data = canonical.loc[canonical.route_id.astype(str).isin(routes)].copy()
    schedule = plan.loc[plan.route_id.astype(str).isin(routes)].copy()
    arrivals = data.loc[np.isfinite(data.arr_ts) & data.vehicle_id.notna()].copy()
    headways = actual_headways(arrivals)
    data["dwell_s"] = data.dep_ts - data.arr_ts
    data["window"] = (data.arr_s // settings["window_s"]).astype(int)
    focal = data.loc[
        ~data.is_first
        & ~data.is_last
        & np.isfinite(data.dwell_s)
        & np.isfinite(data.arr_ts)
        & data.dwell_s.between(0, settings["dwell_max_s"])
    ]
    dwell = headways.merge(
        focal[KEY + ["dwell_s", "window"]], on=KEY, validate="many_to_one"
    )
    dwell = dwell.loc[
        ~dwell.simultaneous & dwell.headway_s.between(0, settings["headway_max_s"])
    ].copy()
    segments = headway_error_segments(
        schedule,
        arrivals,
        min_s=settings["schedule_min_s"],
        max_s=settings["schedule_max_s"],
        error_clip_s=settings["error_clip_s"],
        window_s=settings["window_s"],
    )
    fe = ["service_date", "route_id", "direction_id", "stop_id", "window"]
    options = {
        "min_group_n": settings["min_group_n"],
        "min_rows": settings["min_rows"],
        "bootstrap_replicates": settings["bootstrap_replicates"],
        "seed": settings["bootstrap_seed"],
    }
    rows = []

    def fit(frame, y, x, name, scope, regime):
        rows.append(
            {
                "analysis": name,
                "scope": scope,
                "regime": regime,
                **fixed_effect_slope(frame, y, x, fe, **options),
            }
        )

    fit(segments, "de", "e", "headway_error_change", "route", "schedule_supported")
    for scope in ["route", "stop", "other_route"]:
        selected = dwell.loc[dwell.scope.eq(scope)]
        for regime, mask in [
            ("short", selected.headway_s.le(settings["short_headway_s"])),
            ("long", selected.headway_s.gt(settings["short_headway_s"])),
        ]:
            fit(
                selected.loc[mask],
                "dwell_s",
                "headway_s",
                "dwell_headway",
                scope,
                regime,
            )
        contrast = selected.loc[
            selected.headway_s.le(settings["blocking_gap_s"])
            | selected.headway_s.between(
                settings["control_gap_min_s"], settings["control_gap_max_s"]
            )
        ].copy()
        contrast["short_gap"] = contrast.headway_s.le(
            settings["blocking_gap_s"]
        ).astype(float)
        fit(
            contrast,
            "dwell_s",
            "short_gap",
            "blocking_gap_contrast",
            scope,
            "gap_vs_control",
        )
    coverage = {
        "routes": sorted(routes),
        "canonical_rows": len(data),
        "arrival_rows": len(arrivals),
        "focal_dwell_rows": len(focal),
        "dwell_pairs": len(dwell),
        "segments": len(segments),
        "simultaneous_pairs": int(headways.simultaneous.sum()),
    }
    return {
        "regressions": pd.DataFrame(rows),
        "headways": headways,
        "segments": segments,
        "coverage": coverage,
    }
