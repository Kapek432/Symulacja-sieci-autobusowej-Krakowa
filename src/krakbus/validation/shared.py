"""Dobowe profile korelacji przyrostów na wspólnych odcinkach poza korytarzem."""

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY


def segment_increments(plan: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Łączy sąsiednie przystanki i oblicza przyrost opóźnienia na odcinku.

    Args:
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        events: Zdarzenia z kluczem (`service_date`, `trip_id`, `stop_sequence`) i
            opóźnieniami w sekundach; `replication` rozróżnia symulacje.

    Returns:
        Pary z `increment_s = next_delay_s - dep_delay_s`, godziną odjazdu modulo 24 i
        replikacją; pary bez skończonych opóźnień są pomijane.

    Raises:
        ValueError: Gdy klucz zdarzenia i replikacji nie jest unikalny.
    """
    values = events[KEY + ["arr_delay_s", "dep_delay_s"]].copy()
    values["replication"] = events.replication if "replication" in events else -1
    if values.duplicated(KEY + ["replication"]).any():
        raise ValueError("duplikaty zdarzeń odcinków")
    current = values.merge(plan, on=KEY, validate="many_to_one")
    following = values[KEY + ["replication", "arr_delay_s"]].rename(
        columns={"stop_sequence": "next_sequence", "arr_delay_s": "next_delay_s"}
    )
    result = current.merge(
        following,
        on=["service_date", "trip_id", "next_sequence", "replication"],
        validate="many_to_one",
    )
    result = result.loc[
        np.isfinite(result.dep_delay_s) & np.isfinite(result.next_delay_s)
    ].copy()
    # Odejmujemy odjazd z początku odcinka od przyjazdu na jego koniec.
    result["increment_s"] = result.next_delay_s - result.dep_delay_s
    result["hour"] = (result.dep_s // 3600 % 24).astype(int)
    return result


def fit_centres(training: pd.DataFrame) -> pd.DataFrame:
    """Wyznacza referencyjne mediany przyrostów na odcinkach z danych calib.

    Args:
        training: Zdarzenia kalibracyjne z kluczem (`service_date`, `trip_id`,
            `stop_sequence`), metadanymi planu i opóźnieniami w sekundach.

    Returns:
        Tabela `route_id`, `stop_id`, `to_stop`, `hour`, `center_s` w sekundach i
        liczebności `n`.

    Raises:
        ValueError: Gdy nie ma poprawnych odcinków do ustalenia median calib.
    """
    plan_columns = [
        c for c in training if c not in {"arr_delay_s", "dep_delay_s", "vehicle_id"}
    ]
    increments = segment_increments(training[plan_columns], training)
    if increments.empty:
        raise ValueError("brak odcinków calib do ustalenia profilu odniesienia")
    return (
        increments.groupby(["route_id", "stop_id", "to_stop", "hour"])
        .increment_s.agg(center_s="median", n="size")
        .reset_index()
    )


def score_shared_segments(pairs, centres, plan, events, reference, protocol):
    """Ocenia korelacje reszt przyrostów linii na wspólnych odcinkach.

    Args:
        pairs: Tabela par linii z `route_a`, `route_b` i metadanymi doboru par.
        centres: Mediany `center_s` przyrostów z calib według linii, odcinka i godziny.
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        events: Zdarzenia z kluczem (`service_date`, `trip_id`, `stop_sequence`) i
            opóźnieniami w sekundach; `replication` rozróżnia symulacje.
        reference: Zdarzenia obserwowane wyznaczające wspólne wsparcie oceny.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Korelacje według dnia, replikacji i okna (`window=-1` oznacza cały dzień); mała
        liczebność lub stałe wartości dają NaN i jawny status.

    Raises:
        ValueError: Gdy predykcje nie pokrywają wymaganego wsparcia obserwowanych
            odcinków.
    """
    if pairs.empty:
        return pd.DataFrame()
    selected_routes = set(pairs.route_a) | set(pairs.route_b)
    observed_increments = segment_increments(plan, reference)
    observed_support = observed_increments.loc[
        observed_increments.route_id.isin(selected_routes), KEY
    ]
    increments = segment_increments(plan, events)
    required = pd.MultiIndex.from_frame(observed_support)
    seeds = events.replication.unique() if "replication" in events else [-1]
    for seed in seeds:
        present = pd.MultiIndex.from_frame(
            increments.loc[increments.replication.eq(seed), KEY]
        )
        if not required.isin(present).all():
            raise ValueError("utrata wymaganego wsparcia wspólnych odcinków")
    if len(required) and not len(seeds):
        raise ValueError("brak predykcji wymaganego wsparcia wspólnych odcinków")
    increments = increments.merge(observed_support, on=KEY, validate="many_to_one")
    increments = increments.loc[increments.route_id.isin(selected_routes)]
    increments = increments.merge(
        centres,
        on=["route_id", "stop_id", "to_stop", "hour"],
        how="left",
        validate="many_to_one",
    )
    # Brak profilu lokalnego zastępuje mediana centrów calib, bez uczenia na dniu oceny.
    increments["residual_s"] = increments.increment_s - increments.center_s.fillna(
        float(centres.center_s.median())
    )
    increments["window"] = (increments.dep_s // protocol.window_s).astype(int)
    cells = (
        increments.groupby(
            ["service_date", "replication", "window", "stop_id", "to_stop", "route_id"]
        )
        .residual_s.mean()
        .unstack("route_id")
    )
    rows = []
    for (day, seed), group in cells.groupby(
        level=["service_date", "replication"], sort=True
    ):
        for pair in pairs.itertuples(index=False):
            joined = group.reindex(columns=[pair.route_a, pair.route_b]).dropna()
            windows = [(-1, joined)] + list(joined.groupby(level="window", sort=True))
            for window, frame in windows:
                n = len(frame)
                if n < protocol.min_n:
                    value, status = np.nan, "insufficient_cells"
                elif frame.iloc[:, 0].std() == 0 or frame.iloc[:, 1].std() == 0:
                    value, status = np.nan, "constant"
                else:
                    value, status = float(frame.iloc[:, 0].corr(frame.iloc[:, 1])), "ok"
                rows.append(
                    {
                        "service_date": day,
                        "replication": seed,
                        "route_a": pair.route_a,
                        "route_b": pair.route_b,
                        "window": window,
                        "n": n,
                        "correlation": value,
                        "status": status,
                    }
                )
    return pd.DataFrame(rows)
