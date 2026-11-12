"""Pojedyncze źródła i dokładna ścieżka kaskady przy gamma=0."""

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.sim.model import scheduled_start, trip_l_min


def sample_sources(net, control, routes, *, seed, count=100, window=(25200, 68400)):
    """Losuje kursy bez zwracania, następnie po jednym odcinku każdego kursu.

    Args:
        net: Oryginalna sieć z uporządkowanymi kluczami wierszy.
        control: Plan C2 m=1 określający kwalifikowane godziny odjazdów [s].
        routes: Linie panelu aktywne w danym dniu.
        seed: Osobny seed panelu, niezależny od wymuszeń modelu.
        count: Liczba różnych kursów źródłowych.
        window: Początek włączny i koniec wyłączny planowego okna odjazdu [s].

    Returns:
        Ramka source_index, trip_id, stop_sequence, row, route_id, control_dep_s
        i eligible_rows_in_trip oraz metadane liczebności populacji. Kolejność
        source_index jest zamrożona, a smoke wybiera prefiks pełnego panelu.
        Capacity i boundary_kind opisują pojemność i koniec ścieżki przed symulacją.

    Raises:
        ValueError: Niepoprawny rozmiar próby, klucze lub zbyt mała populacja.
    """
    if count < 1 or not net.stop_times[["trip_id", "stop_sequence"]].equals(
        control.stop_times[["trip_id", "stop_sequence"]]
    ):
        raise ValueError("niepoprawna próba lub klucze źródeł")
    rows = control.stop_times.copy()
    rows["row"] = np.arange(len(rows))
    rows["route_id"] = rows.trip_id.map(net.trips.route_id).astype(str)
    eligible = rows.loc[
        rows.route_id.isin(routes)
        & rows.seg_id.ge(0)
        & rows.dep_s.ge(window[0])
        & rows.dep_s.lt(window[1])
    ]
    by_trip = {t: g for t, g in eligible.groupby("trip_id", sort=True)}
    population = sorted(by_trip)
    if len(population) < count:
        raise ValueError("za mało kwalifikowanych kursów")
    rng = np.random.default_rng(CalibrationContext.day_seed(seed, net.service_date))
    selected = rng.choice(np.array(population), size=count, replace=False)
    selected_positions = np.flatnonzero(
        net.trips.route_id.astype(str).isin(routes).to_numpy()
    )
    _, capacity, kind = chain_geometry(net, selected_positions)
    at = pd.Series(np.arange(len(net.trips)), index=net.trips.index)
    result = []
    for i, t in enumerate(selected):
        group = by_trip[t]
        row = group.iloc[int(rng.integers(len(group)))]
        result.append(
            {
                "source_index": i,
                "trip_id": t,
                "stop_sequence": row.stop_sequence,
                "row": int(row.row),
                "route_id": row.route_id,
                "control_dep_s": float(row.dep_s),
                "eligible_rows_in_trip": len(group),
                "capacity": int(capacity[int(at[t])]),
                "boundary_kind": kind[int(at[t])],
            }
        )
    return pd.DataFrame(result), {
        "eligible_courses": len(population),
        "eligible_events": len(eligible),
        "sampled_courses": count,
    }


def chain_geometry(net, selected):
    """Wyznacza jednoznacznych następców, pojemność i typ końca wybranej ścieżki.

    Args:
        net: Pełna sieć z relacją bezpośredniego poprzednika.
        selected: Pozycje kursów panelu, poza panelem krawędzie są ucięte.

    Returns:
        Tablice child, capacity i end_kind w kolejności pełnej sieci. child=-1
        kończy ścieżkę; end_kind rozróżnia service_end i scope_cut.

    Raises:
        ValueError: Rozgałęzienie, cykl lub niepoprawna kolejność poprzedników.
    """
    tr = net.trips
    at = pd.Series(np.arange(len(tr)), index=tr.index)
    parent = tr.prev_trip.map(at).fillna(-1).to_numpy(int)
    child_all = np.full(len(tr), -1)
    for p, q in enumerate(parent):
        if q < 0:
            continue
        if q >= p or child_all[q] >= 0:
            raise ValueError("kaskada wymaga uporządkowanych łańcuchów bez rozgałęzień")
        child_all[q] = p
    chosen = np.zeros(len(tr), bool)
    chosen[selected] = True
    child = np.where(
        chosen & (child_all >= 0) & chosen[np.maximum(child_all, 0)], child_all, -1
    )
    capacity = np.ones(len(tr), int)
    kind = np.where(child_all >= 0, "scope_cut", "service_end").astype(object)
    for p in range(len(tr) - 1, -1, -1):
        if child[p] >= 0:
            capacity[p] = 1 + capacity[child[p]]
            kind[p] = kind[child[p]]
    return child, capacity, kind


def prepare_trace(net, variants, selected, model):
    """Przygotowuje stałą geometrię i parametry dla wielu źródeł jednej sieci.

    Args:
        net: Pełna sieć w kanonicznej kolejności kursów i wierszy.
        variants: Fizyczne plany C2 w identycznej kolejności kluczy.
        selected: Pozycje kursów panelu.
        model: Parametry lokalnych minimów obrotu [s].

    Returns:
        Słownik tablic first/last/row_trip, child/capacity/kind, selected_mask,
        minima, route oraz arr/dep/end/lay o kształcie (m,kurs) [s]. Kontekst
        należy stosować wyłącznie z tymi samymi wejściami i wariantami.

    Raises:
        ValueError: Niezgodne klucze planów lub nieliniowa topologia.
    """
    tr, st = net.trips, net.stop_times
    first = tr.row_start.to_numpy(int)
    last = first + tr.n_rows.to_numpy(int) - 1
    child, capacity, kind = chain_geometry(net, selected)
    mask = np.zeros(len(tr), bool)
    mask[selected] = True
    for target in variants.values():
        if not target.trips.index.equals(tr.index) or not target.stop_times[
            ["trip_id", "stop_sequence", "t_s"]
        ].equals(st[["trip_id", "stop_sequence", "t_s"]]):
            raise ValueError("niezgodne plany kaskady")
    return {
        "first": first,
        "last": last,
        "row_trip": np.repeat(np.arange(len(tr)), tr.n_rows.to_numpy(int)),
        "child": child,
        "capacity": capacity,
        "kind": kind,
        "selected_mask": mask,
        "minima": trip_l_min(net, model),
        "route": tr.route_id.astype(str).to_numpy(),
        "arr": np.array(
            [n.stop_times.arr_s.to_numpy()[first] for n in variants.values()]
        ),
        "dep": np.array(
            [n.stop_times.dep_s.to_numpy()[first] for n in variants.values()]
        ),
        "end": np.array(
            [n.stop_times.arr_s.to_numpy()[last] for n in variants.values()]
        ),
        "lay": np.array([n.trips.layover_in_s.to_numpy() for n in variants.values()]),
    }


def trace_cascade(
    net,
    variants,
    selected,
    baseline,
    increments,
    delta,
    model,
    source_row,
    *,
    amplitude=300.0,
    thresholds=(10, 30, 60),
    origins=None,
    prepared=None,
):
    """Liczy efekt pojedynczego odcinka wzdłuż wybranego łańcucha.

    Args:
        net: Oryginalna pełna sieć określająca indeksy wierszy i kursów.
        variants: Mnożnik -> fizyczny plan C2 z zachowanymi kluczami i czasami jazdy.
        selected: Pozycje kursów panelu.
        baseline: Opóźnienia A=0 [s], kształt (m, wiersz), z pełnego silnika C4.
        increments: Zamrożone bazowe przyrosty kontroli [s], po jednym na wiersz.
        delta: Resztkowe opóźnienia kursów [s], po jednym na kurs.
        model: Parametry gamma=0, minimum jazdy i lokalnych obrotów [s].
        source_row: Pozycja jednego odcinka wychodzącego w stop_times.
        amplitude: Nieujemny przyrost odcinka [s].
        thresholds: Praktyczne progi wielkości kaskady [s].
        origins: Linia -> pochodzenie route/group parametrów; opcjonalnie pusta mapa.
        prepared: Opcjonalny kontekst prepare_trace dla tych samych wejść. Baseline
            musi być wcześniej sprawdzony jako skończony na całym panelu.

    Returns:
        Para tabeli rozmiarów i mapy kurs -> wektor maksymalnych przyrostów [s]
        po wszystkich m. Root ma przyrost dopiero za odcinkiem źródłowym;
        następcy mają ten sam przyrost na wszystkich swoich wierszach.

    Raises:
        ValueError: Niewłaściwe źródło, model, niechronologiczna topologia lub dane.
        AssertionError: Naruszenie monotoniczności lub fizycznego obrotu.
    """
    st = net.stop_times
    if (
        model.gamma != 0
        or model.min_travel_s is None
        or model.min_travel_s <= 0
        or not np.isfinite(amplitude)
        or amplitude < 0
        or not 0 <= source_row < len(st)
        or st.seg_id.iloc[source_row] < 0
    ):
        raise ValueError("niepoprawne pojedyncze źródło lub model")
    context = (
        prepare_trace(net, variants, selected, model) if prepared is None else prepared
    )
    first, last = context["first"], context["last"]
    root = int(context["row_trip"][source_row])
    if not context["selected_mask"][root] or baseline.shape != (len(variants), len(st)):
        raise ValueError("źródło lub baseline poza panelem")
    if (
        prepared is None
        and not np.isfinite(
            baseline[:, context["selected_mask"][context["row_trip"]]]
        ).all()
    ):
        raise ValueError("nieskończony baseline panelu")
    child, capacity, kind = context["child"], context["capacity"], context["kind"]
    minima = context["minima"]
    travel = float(st.t_s.iloc[source_row])
    raw = float(increments[source_row])
    effective = max(raw + amplitude, model.min_travel_s - travel) - max(
        raw, model.min_travel_s - travel
    )
    if not np.isfinite(effective):
        raise ValueError("nieskończona dawka")
    effect = np.full(len(variants), effective)
    effects = {root: effect.copy()}
    current = root
    while child[current] >= 0 and np.any(effect > 0):
        p = child[current]
        previous = effect.copy()
        end = baseline[:, last[current]] + previous
        shift = np.maximum.reduce(
            [
                np.full(len(variants), delta[p]),
                end + minima[p] - context["lay"][:, p],
                end + context["end"][:, current] - context["arr"][:, p],
            ]
        )
        shift = scheduled_start(shift, model)
        e = shift - baseline[:, first[p]]
        assert np.all(e >= -1e-6) and np.all(e <= previous + 1e-6)
        # Max nie powiększa różnicy: zero pozostaje pochłonięte. Zerujemy tylko
        # ujemne odchyłki zaokrąglenia dopuszczone powyższą kontrolą.
        effect = np.where(previous == 0, 0.0, np.maximum(0.0, e))
        arrival = context["arr"][:, p] + baseline[:, first[p]] + effect
        departure = context["dep"][:, p] + baseline[:, first[p]] + effect
        available = context["end"][:, current] + end
        assert np.all(arrival >= available - 1e-6) and np.all(
            departure >= available + minima[p] - 1e-6
        )
        effects[p] = effect.copy()
        current = p
    origins = origins or {}
    records = []
    for i, m in enumerate(variants):
        for threshold in thresholds:
            affected = [p for p, e in effects.items() if e[i] >= threshold]
            lines = set(context["route"][affected])
            local = sum(origins.get(context["route"][p]) == "route" for p in affected)
            records.append(
                {
                    "factor": m,
                    "threshold_s": threshold,
                    "size": len(affected),
                    "indirect_size": len(affected) - int(effective >= threshold),
                    "lines": len(lines),
                    "local_affected": local,
                    "group_affected": len(affected) - local,
                    "capacity": int(capacity[root]),
                    "boundary_limited": bool(
                        current in effects
                        and child[current] < 0
                        and effects[current][i] >= threshold
                    ),
                    "boundary_kind": kind[root],
                    "nominal_dose_s": amplitude,
                    "effective_dose_s": effective,
                }
            )
    return pd.DataFrame(records), effects
