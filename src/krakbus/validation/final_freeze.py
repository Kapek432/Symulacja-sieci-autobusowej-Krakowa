"""Kwalifikacja dni do końcowej serii przed obliczeniem błędów modeli."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

from krakbus.config import Config


def qualify_routes(
    observed: pd.DataFrame,
    planned_routes: list[str],
    training_days: list[str],
    *,
    min_events: int = 200,
    min_days: int = 3,
) -> pd.DataFrame:
    """Kwalifikuje linie do fitu lokalnego na podstawie pokrycia treningowego.

    Args:
        observed: Kanoniczne obserwacje z kolumnami route_id, service_date
            i arr_delay_s (sekundy). Braki i nieskończone opóźnienia nie liczą
            się jako poprawne przyjazdy.
        planned_routes: Linie rozkładowe, dla których trzeba rozliczyć pokrycie,
            także przy braku obserwacji.
        training_days: Zamrożone daty CALIB w formacie ISO.
        min_events: Minimalna liczba poprawnych przyjazdów na linię.
        min_days: Minimalna liczba różnych dni z poprawnymi przyjazdami.
            To próg pokrycia, a nie gwarancja identyfikowalności parametrów.

    Returns:
        Tabela route_id, n_good, observed_days i status. Status eligible
        dopuszcza fit; pozostałe to no_observations, low_n i low_days.
        Linie bez dostatecznych danych zachowują model grupowy.

    Raises:
        ValueError: Próg nie jest dodatni albo obserwacja pochodzi spoza CALIB.
    """
    if min_events < 1 or min_days < 1:
        raise ValueError("progi kwalifikacji muszą być dodatnie")
    if not observed.service_date.isin(training_days).all():
        raise ValueError("obserwacje spoza CALIB")
    good = observed.loc[np.isfinite(observed.arr_delay_s)].copy()
    good["route_id"] = good.route_id.astype(str)
    counts = good.groupby("route_id").agg(
        n_good=("arr_delay_s", "size"), observed_days=("service_date", "nunique")
    )
    result = counts.reindex(sorted(set(map(str, planned_routes)))).fillna(0)
    result = result.astype({"n_good": int, "observed_days": int})
    result["status"] = np.select(
        [
            result.n_good.eq(0),
            result.n_good.lt(min_events),
            result.observed_days.lt(min_days),
        ],
        ["no_observations", "low_n", "low_days"],
        default="eligible",
    )
    return result.rename_axis("route_id").reset_index()


def qualify_days(
    registry: pd.DataFrame, decision: dict, config: Config
) -> pd.DataFrame:
    """Przypisuje doby do rozłącznych kohort na podstawie jakości i okien dat.

    Args:
        registry: Rejestr dni z kolumnami service_date, status, n_events,
            max_gap_min, data_until i calendar_stamp. Czas data_until obejmuje
            koniec dostępnego okna loggera, a przerwy są podane w minutach.
        decision: Klucze calib_window, selection_window i test_window zawierają
            domknięte przedziały dat ISO; latest_candidate_service_date ogranicza
            ostatnią dopuszczoną dobę obsługi.
        config: Progi jakości, końca nocnego okna oraz strefa czasu.

    Returns:
        Tabela service_date, status, cohort, day_type i reason, posortowana
        według doby. Dni specjalne mają odrębne kohorty special_calib,
        special_selection i special_test. Każda doba ma dokładnie jedną rolę.
        Kolumny błędów modeli nie uczestniczą w kwalifikacji.

    Raises:
        ValueError: Brakuje kolumn, daty są powtórzone lub niepoprawne,
            okna nakładają się albo nie są uporządkowane chronologicznie.
    """
    required = {
        "service_date",
        "status",
        "n_events",
        "max_gap_min",
        "data_until",
        "calendar_stamp",
    }
    if not required.issubset(registry.columns):
        raise ValueError("brak kolumn rejestru dni")
    if registry.service_date.duplicated().any():
        raise ValueError("powtórzone doby obsługi")
    windows = {}
    last = None
    for cohort in ["calib", "selection", "test"]:
        start, end = [date.fromisoformat(str(d)) for d in decision[cohort + "_window"]]
        if start > end or (last is not None and start <= last):
            raise ValueError("okna nakładają się albo są niechronologiczne")
        windows[cohort] = (start, end)
        last = end
    cutoff = date.fromisoformat(decision["latest_candidate_service_date"])
    result = []
    for row in registry.sort_values("service_date").itertuples(index=False):
        day = date.fromisoformat(str(row.service_date))
        special = row.status == "special"
        day_type = (
            "special" if special else ("weekend" if day.weekday() >= 5 else "weekday")
        )
        cohort, reason = "excluded", ""
        selected = next(
            (name for name, (a, b) in windows.items() if a <= day <= b), None
        )
        # Warunek końca nocy dotyczy doby obsługi, nie daty UTC pliku loggera.
        need = datetime.combine(day + timedelta(days=1), datetime.min.time()).replace(
            hour=config.days.night_end_hour, tzinfo=ZoneInfo(config.data.timezone)
        )
        until = pd.to_datetime(row.data_until, errors="coerce", utc=True)
        if day > cutoff or selected is None:
            reason = "poza zamrożonym zakresem"
        elif (
            pd.isna(until)
            or until.timestamp() < need.timestamp()
            or row.status == "provisional"
        ):
            reason = "niekompletne okno nocne"
        elif pd.isna(row.n_events) or row.n_events < config.days.min_events:
            reason = "zbyt mała liczba zdarzeń"
        elif pd.isna(row.max_gap_min) or row.max_gap_min > config.days.max_gap_min:
            reason = "luka przekracza próg jakości"
        elif pd.isna(row.calendar_stamp) or not str(row.calendar_stamp):
            reason = "brak wersji rozkładu"
        elif row.status not in ["complete", "special"]:
            reason = "niewystarczająca jakość dnia"
        else:
            cohort = ("special_" if special else "") + selected
        result.append(
            {
                "service_date": str(day),
                "status": row.status,
                "cohort": cohort,
                "day_type": day_type,
                "reason": reason,
            }
        )
    return pd.DataFrame(
        result, columns=["service_date", "status", "cohort", "day_type", "reason"]
    )
