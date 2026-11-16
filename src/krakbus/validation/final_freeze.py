"""Kwalifikacja dni do końcowej serii przed obliczeniem błędów modeli."""

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pandas as pd

from krakbus.config import Config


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
