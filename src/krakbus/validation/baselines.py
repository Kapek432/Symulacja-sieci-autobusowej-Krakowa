"""Rozkład, rekurencyjny AR i empiryczne przyrosty dopasowane tylko na calib."""

import hashlib
from collections.abc import Iterator

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY
from krakbus.sim.network import select_trips
from krakbus.sim.run import to_events
from krakbus.validation.inputs import Inputs
from krakbus.validation.protocol import Protocol


def fit_baselines(
    training: pd.DataFrame, assignments: dict, protocol: Protocol
) -> dict:
    """Dopasowuje modele odniesienia wyłącznie do dni calib i dozwolonych linii.

    Args:
        training: Zdarzenia kalibracyjne z kluczem (`service_date`, `trip_id`,
            `stop_sequence`), metadanymi planu i opóźnieniami w sekundach.
        assignments: Przypisanie identyfikatora linii do grupy kalibracyjnej.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Słownik `ar`, `increments`, `starts`, `assignments`, `training_days`; przyrosty,
        reszty i początkowe opóźnienia w sekundach.

    Raises:
        ValueError: Gdy dane wykraczają poza calib, zawierają duplikaty lub brak
            użytecznych par i początków kursów.
    """
    if set(training.service_date) - set(protocol.calibration_days):
        raise ValueError("baseline może używać wyłącznie dni calib")
    train = training.copy()
    if protocol.model_mode == "spatial_loo":
        train = train.loc[~train.route_id.astype(str).isin(protocol.excluded_routes)]
    if train.empty:
        raise ValueError("brak danych calib baseline'u")
    if train.duplicated(KEY).any():
        raise ValueError("duplikaty treningu baseline'u")
    train["route_id"] = train.route_id.astype(str)
    train["group"] = train.route_id.map(assignments).fillna("pooled")
    train["hour"] = (train.dep_s // 3600 % 24).astype(int)
    following = train[KEY + ["arr_delay_s"]].rename(
        columns={"stop_sequence": "next_sequence", "arr_delay_s": "y"}
    )
    pairs = train.merge(
        following,
        on=["service_date", "trip_id", "next_sequence"],
        validate="many_to_one",
    )
    pairs = pairs.loc[np.isfinite(pairs.y) & np.isfinite(pairs.dep_delay_s)].copy()
    # Przyrost na odcinku to opóźnienie kolejnego przyjazdu minus bieżącego odjazdu.
    pairs["increment"] = pairs.y - pairs.dep_delay_s
    if pairs.empty:
        raise ValueError("brak sąsiednich par calib baseline'u")
    fits = []
    ar_pairs = pairs.loc[np.isfinite(pairs.arr_delay_s)]
    if ar_pairs.empty:
        raise ValueError("brak obserwowanych par AR w calib")

    def fit(frame, level, key):
        x, y = frame.arr_delay_s.to_numpy(float), frame.y.to_numpy(float)
        # Współczynnik AR to cov(x, y) / var(x); dla stałego x wybieramy phi=0.
        centered = x - x.mean()
        phi = (
            float(np.dot(centered, y - y.mean()) / np.dot(centered, centered))
            if np.ptp(x)
            else 0.0
        )
        # Ograniczenie |phi| < 1 zapobiega rozbieganiu rekurencji w długich kursach.
        phi = float(np.clip(phi, -0.99, 0.99))
        intercept = float(y.mean() - phi * x.mean())
        fits.append(
            {
                "level": level,
                "key": key,
                "n": len(frame),
                "phi": phi,
                "intercept": intercept,
                "residuals": np.sort(y - intercept - phi * x),
            }
        )

    for level, col in (("route", "route_id"), ("group", "group")):
        for key, frame in ar_pairs.groupby(col, sort=True):
            if len(frame) >= protocol.min_training_n:
                fit(frame, level, str(key))
    fit(ar_pairs, "pooled", "pooled")
    starts = train.loc[train.position.eq(0)].copy()
    starts["initial_delay_s"] = starts.dep_delay_s.where(
        np.isfinite(starts.dep_delay_s), starts.arr_delay_s
    )
    starts = starts.loc[np.isfinite(starts.initial_delay_s)]
    if starts.empty:
        raise ValueError("brak obserwowanych początków kursów calib")
    return {
        "ar": pd.DataFrame(fits),
        "increments": pairs,
        "starts": starts,
        "assignments": dict(assignments),
        "training_days": tuple(sorted(train.service_date.unique())),
    }


def _pools(fitted, protocol):
    levels = (
        ("route_segment_hour", ["route_id", "stop_id", "to_stop", "hour"]),
        ("route_hour", ["route_id", "hour"]),
        ("group_hour", ["group", "hour"]),
        ("pooled_hour", ["hour"]),
    )
    pools = {}
    pairs = fitted["increments"]
    for level, columns in levels:
        for key, frame in pairs.groupby(columns, sort=True):
            if len(frame) >= protocol.min_training_n:
                key = key if isinstance(key, tuple) else (key,)
                pools[(level, *key)] = np.sort(frame.increment.to_numpy(float))
    pools[("pooled",)] = np.sort(pairs.increment.to_numpy(float))
    return pools


def predict_baseline(
    fitted: dict, name: str, inputs: Inputs, protocol: Protocol
) -> pd.DataFrame:
    """Generuje replikacje modelu rozkładowego, autoregresyjnego lub empirycznego.

    Args:
        fitted: Wynik `fit_baselines`: modele AR, przyrosty, początki kursów i
            przypisania grup.
        name: Nazwa modelu odniesienia: `schedule`, `ar` lub `empirical`.
        inputs: Zweryfikowane wejścia walidacji: sieci dzienne, obserwacje, trening i
            rejestr modeli.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Zdarzenia z opóźnieniami w sekundach i kolumną `fallback` określającą poziom
        puli; pusta ramka przy braku aktywnych kursów.

    Raises:
        ValueError: Gdy nazwa modelu odniesienia jest nieznana.
    """
    frames = list(iter_baseline(fitted, name, inputs, protocol))
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()


def iter_baseline(
    fitted: dict, name: str, inputs: Inputs, protocol: Protocol
) -> Iterator[pd.DataFrame]:
    """Generuje po jednym przebiegu modelu odniesienia, budując pule tylko raz.

    Args:
        fitted: Zamrożone parametry AR, pule przyrostów i początków kursów.
        name: Wariant schedule, ar albo empirical.
        inputs: Sieci GTFS indeksowane datą obsługi.
        protocol: Doby, linie, seedy i minimalna liczebność pul.

    Yields:
        Zdarzenia jednej doby i jednego seedu z opóźnieniami w sekundach.

    Raises:
        ValueError: Nieznany wariant modelu odniesienia.
    """
    if name not in ("schedule", "ar", "empirical"):
        raise ValueError("nieznany baseline")
    models = {(r.level, r.key): r for r in fitted["ar"].itertuples(index=False)}
    pools = _pools(fitted, protocol) if name == "empirical" else {}
    start_pools = {
        ("pooled", "pooled"): fitted["starts"].initial_delay_s.to_numpy(float)
    }
    for level, column in (("route", "route_id"), ("group", "group")):
        for key, frame in fitted["starts"].groupby(column, sort=True):
            if len(frame) >= protocol.min_training_n:
                start_pools[(level, str(key))] = np.sort(
                    frame.initial_delay_s.to_numpy(float)
                )
    for _, days in protocol.cohorts:
        for day in days:
            net = inputs.networks[day]
            selected = select_trips(net, list(protocol.routes))
            if not len(selected):
                continue
            for seed in protocol.seeds:
                delays = np.full(len(net.stop_times), np.nan)
                fallbacks = np.full(len(net.stop_times), "schedule", dtype=object)
                for index in selected:
                    trip = net.trips.iloc[index]
                    trip_id = str(net.trips.index[index])
                    route = str(trip.route_id)
                    group = fitted["assignments"].get(route, "pooled")
                    first, size = int(trip.row_start), int(trip.n_rows)
                    if not size:
                        continue
                    if name == "schedule":
                        delays[first : first + size] = 0.0
                        continue
                    # Tożsamość dnia/kursu stabilizuje losowania niezależnie od kolejności linii.
                    digest = hashlib.sha256(f"{day}|{trip_id}|{name}".encode()).digest()
                    rng = np.random.default_rng(
                        np.random.SeedSequence(
                            [seed, int.from_bytes(digest[:8], "little")]
                        )
                    )
                    candidates = [
                        ("route", route),
                        ("group", group),
                        ("pooled", "pooled"),
                    ]
                    initial_key = next(key for key in candidates if key in start_pools)
                    delays[first] = rng.choice(start_pools[initial_key])
                    fallbacks[first] = "initial:" + initial_key[0]
                    model = next(models[key] for key in candidates if key in models)
                    st = net.stop_times.iloc[first : first + size]
                    stops, departure = st.stop_id.to_numpy(), st.dep_s.to_numpy()
                    if name == "ar":
                        residuals = rng.choice(model.residuals, size=max(0, size - 1))
                        for j in range(1, size):
                            delays[first + j] = (
                                model.intercept
                                + model.phi * delays[first + j - 1]
                                + residuals[j - 1]
                            )
                            fallbacks[first + j] = model.level
                    else:
                        for j in range(1, size):
                            hour = int(departure[j - 1] // 3600 % 24)
                            keys = [
                                (
                                    "route_segment_hour",
                                    route,
                                    stops[j - 1],
                                    stops[j],
                                    hour,
                                ),
                                ("route_hour", route, hour),
                                ("group_hour", group, hour),
                                ("pooled_hour", hour),
                                ("pooled",),
                            ]
                            pool_key = next(key for key in keys if key in pools)
                            delays[first + j] = delays[first + j - 1] + rng.choice(
                                pools[pool_key]
                            )
                            fallbacks[first + j] = pool_key[0]
                events = to_events(
                    net, selected, delays, f"baseline-{name}-{day}-{seed}", seed
                )
                events["fallback"] = fallbacks[np.isfinite(delays)]
                yield events.assign(
                    replication=seed,
                    variant=name,
                    cohort=protocol.cohort_for(day),
                    model_mode=protocol.model_mode,
                )
