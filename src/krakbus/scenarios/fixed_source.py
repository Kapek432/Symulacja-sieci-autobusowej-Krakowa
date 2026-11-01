"""C3: stałe klucze szoku i przyrosty tła przy zmianie rzeczywistej rezerwy."""

from dataclasses import replace

import numpy as np
import pandas as pd

from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.threshold_metrics import chronology_audit, measure_effect
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments, chronological_increment, trip_l_min
from krakbus.sim.network import chain_order, select_trips
from krakbus.sim.run import to_events


def fixed_forcing(control, target, noise, model):
    """Przenosi wymuszenia kontroli na te same zdarzenia nowego planu.

    Args:
        control: Plan C2 m=1 definiujący pory dryfu i odczyty pola u.
        target: Plan wariantu z identyczną kolejnością kursów i zdarzeń.
        noise: Wspólny Noise, którego u obejmuje oba plany; wejście niemutowane.
        model: Zamrożone parametry gamma=0 z dodatnim minimum jazdy [s].

    Returns:
        Noise z korektą eta [s], dający te same bazowe przyrosty co kontrola.
        Delta i u pozostają współdzielone. Korekta eta nie jest nową kalibracją.

    Raises:
        ValueError: Zmienione klucze, czasy jazdy lub postoje między planami.
        AssertionError: Niezgodność zamrożonych wymuszeń z tolerancją 1 mikrosekundy.
    """
    if (
        not control.trips.index.equals(target.trips.index)
        or not control.stop_times[["trip_id", "stop_sequence", "t_s"]].equals(
            target.stop_times[["trip_id", "stop_sequence", "t_s"]]
        )
        or not np.allclose(
            control.stop_times.dep_s - control.stop_times.arr_s,
            target.stop_times.dep_s - target.stop_times.arr_s,
            atol=1e-6,
            rtol=0,
        )
    ):
        raise ValueError("C3 wymaga tych samych kluczy, jazd i postojów")
    baseline = base_increments(control, noise, model)
    original = base_increments(target, noise, model)
    changed = replace(noise, eta=noise.eta + (baseline - original))
    injected = base_increments(target, changed, model)
    np.testing.assert_allclose(injected, baseline, atol=1e-6, rtol=0)
    np.testing.assert_allclose(
        chronological_increment(injected, target.stop_times.t_s, model),
        chronological_increment(baseline, control.stop_times.t_s, model),
        atol=1e-6,
        rtol=0,
    )
    return changed


def inject_fixed(net, noise, keys, amplitude):
    """Dodaje szok wyłącznie do podanych zdarzeń, bez filtrowania nowego czasu.

    Args:
        net: Pełny nowy plan z kluczami trip_id, stop_sequence i seg_id.
        noise: Szum wariantu z zamrożonymi przyrostami tła [s].
        keys: Unikalna ramka trip_id, stop_sequence źródeł wybranych w kontroli.
        amplitude: Nieujemny skończony przyrost na każde zdarzenie odcinka [s].

    Returns:
        Kopia Noise z nowym eta; pozostałe składniki i wejściowe eta niemutowane.

    Raises:
        ValueError: Błędna amplituda, powtórzone/nieistniejące klucze lub koniec kursu.
    """
    if not np.isfinite(amplitude) or amplitude < 0:
        raise ValueError("niepoprawna amplituda")
    cols = ["trip_id", "stop_sequence"]
    if keys.duplicated(cols).any():
        raise ValueError("powtórzone klucze źródeł")
    index = pd.MultiIndex.from_frame(net.stop_times[cols])
    selected = pd.MultiIndex.from_frame(keys[cols])
    if not selected.isin(index).all():
        raise ValueError("brak kluczy źródeł w planie")
    hit = index.isin(selected)
    if net.stop_times.loc[hit, "seg_id"].lt(0).any():
        raise ValueError("szok nie może trafić końca kursu")
    return replace(noise, eta=noise.eta + amplitude * hit)


def fixed_pair(
    net,
    target,
    model,
    noise,
    ends,
    routes,
    keys,
    raw,
    *,
    save_events=False,
    reference=None,
):
    """Liczy parę C3 przy stałych źródłach i już zamrożonych wymuszeniach.

    Args:
        net: Oryginalna sieć definiująca kohortę [07:00,23:00).
        target: Fizyczny plan C2 jednego mnożnika, w tej samej kolejności kluczy.
        model: Zamrożone parametry gamma=0 z min_travel_s=1 s.
        noise: Noise po fixed_forcing, zgodny z target.
        ends: Bank calib opóźnień poprzedników spoza zakresu [s].
        routes: Linie zakresu aktywne danego dnia.
        keys: Zamrożone zdarzenia źródłowe kontroli m=1, przed wyborem zakresu.
        raw: Projekt zawierający progi przyrostu i oryginalny horyzont metryk [s].
        save_events: Czy zachować pełne zdarzenia obu amplitud.
        reference: Opcjonalny zweryfikowany baseline tego planu, zakresu i Noise.

    Returns:
        Metryki shock, diagnostyka, ekspozycja z nowymi godzinami, opcjonalnie
        zdarzenia. Dawka nominalna i po ograniczeniu jazdy dotyczą wybranego zakresu.

    Raises:
        ValueError: Niepoprawne klucze szoku lub nieskończone/ujemne efekty.
        AssertionError: Naruszenie chronologii, dostępności, grafu lub kontroli A=0.
    """
    sel = select_trips(net, routes)
    first = net.trips.row_start.to_numpy(int)
    last = first + net.trips.n_rows.to_numpy(int) - 1
    trip_rows = np.repeat(np.arange(len(net.trips)), net.trips.n_rows.to_numpy(int))
    active = np.isin(trip_rows, sel)
    segments = np.concatenate([np.arange(first[p], last[p]) for p in sel])
    start = chronological_boundary(target, sel, noise, model, ends)
    if reference is None:
        reference = run_chronological(target, sel, noise, model, start)
        zero = run_chronological(
            target, sel, inject_fixed(target, noise, keys, 0), model, start
        )
        assert np.array_equal(zero, reference, equal_nan=True)
    changed = inject_fixed(target, noise, keys, 300)
    delay = run_chronological(target, sel, changed, model, start)
    exposure = target.stop_times.merge(
        keys[["trip_id", "stop_sequence"]],
        on=["trip_id", "stop_sequence"],
        validate="one_to_one",
    )
    exposure["route_id"] = exposure.trip_id.map(target.trips.route_id).astype(str)
    exposure = exposure.loc[
        exposure.route_id.isin(routes),
        ["trip_id", "stop_sequence", "dep_s", "route_id"],
    ]
    roots = set(exposure.trip_id)
    reached = descendants(target.trips.iloc[sel], roots)
    outside = active & ~target.stop_times.trip_id.isin(reached).to_numpy()
    effect = delay - reference
    assert np.all(effect[active] >= -1e-6) and np.allclose(
        effect[outside], 0, atol=1e-6, rtol=0
    )
    before = base_increments(target, noise, model)
    after = base_increments(target, changed, model)
    effective = chronological_increment(
        after, target.stop_times.t_s.to_numpy(), model
    ) - chronological_increment(before, target.stop_times.t_s.to_numpy(), model)
    nominal = after - before
    assert np.isclose(nominal[active].sum(), 300 * len(exposure), atol=1e-6, rtol=0)
    order = chain_order(net, sel)
    linked = order.loc[order.prev_sel.ge(0)]
    p, q = linked.trip.to_numpy(int), linked.prev_sel.to_numpy(int)
    minima = trip_l_min(target, model)
    audits = []
    for amplitude, value in [(0, reference), (300, delay)]:
        arr = target.stop_times.arr_s.to_numpy() + value
        dep = target.stop_times.dep_s.to_numpy() + value
        durations = arr[segments + 1] - dep[segments]
        margin = dep[first[p]] - arr[last[q]] - minima[p]
        audit = chronology_audit(target, sel, value)
        assert audit["negative_travel_count"] == audit["overlapping_trips"] == 0
        assert (
            np.isfinite(value[active]).all()
            and np.all(durations >= model.min_travel_s - 1e-6)
            and np.all(margin >= -1e-6)
        )
        checked = 0
        if ends is not None:
            for child in start:
                parent = target.trips.prev_trip.iloc[child]
                if parent in ends and np.isfinite(ends[parent]):
                    available = target.trips.loc[parent, "end_s"] + ends[parent]
                    assert (
                        arr[first[child]] >= available - 1e-6
                        and dep[first[child]] >= available + minima[child] - 1e-6
                    )
                    checked += 1
        audits.append(
            audit
            | {
                "amplitude_s": amplitude,
                "direct_courses": len(roots),
                "exposed_events": len(exposure),
                "nominal_dose_s": amplitude * len(exposure),
                "effective_dose_s": float(effective[active].sum())
                if amplitude
                else 0.0,
                "minimum_actual_travel_s": float(durations.min()),
                "minimum_turnaround_violations": int((margin < -1e-6).sum()),
                "boundary_checked": checked,
                "outside_graph_max_abs_s": float(abs(effect[outside]).max())
                if outside.any()
                else 0.0,
            }
        )
    thresholds = sorted({raw["affected_threshold_s"], *raw["sensitivity_thresholds_s"]})
    metrics = []
    for amplitude, value in [(0, reference), (300, delay)]:
        metrics.append(
            measure_effect(
                net, sel, value, reference, roots, thresholds, raw["metric_horizon_s"]
            ).assign(amplitude_s=amplitude, contrast="shock")
        )
    tables = {
        "metrics.parquet": pd.concat(metrics, ignore_index=True),
        "chronology.parquet": pd.DataFrame(audits),
        "exposure.parquet": exposure,
    }
    if save_events:
        tables["events.parquet"] = pd.concat(
            [
                to_events(target, sel, v, f"C3-a{a}", 0).assign(amplitude_s=a)
                for a, v in [(0, reference), (300, delay)]
            ],
            ignore_index=True,
        )
    return tables
