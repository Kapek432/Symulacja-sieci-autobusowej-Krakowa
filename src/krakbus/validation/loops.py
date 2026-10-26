"""Pochłanianie opóźnień na pętli według rzeczywistych poprzedników GTFS."""

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY


def loop_pairs(
    plan: pd.DataFrame, values: pd.DataFrame, *, require_same_vehicle=False
) -> pd.DataFrame:
    """Dobiera końce i początki kolejnych kursów według poprzedników GTFS.

    Args:
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        values: Zdarzenia z kluczem przystankowym, `arr_delay_s` i `dep_delay_s`;
            opcjonalnie `vehicle_id`.
        require_same_vehicle: Czy wymagać tego samego niepustego `vehicle_id` na końcu i
            początku pary kursów.

    Returns:
        Pary z `reserve_s` i `absorption_s` w sekundach; brak opóźnień, ujemny postój
        lub niespełniona zgodność pojazdu usuwa parę.

    Raises:
        ValueError: Gdy plan nie określa poprzedników kursów i długości postoju.
    """
    if not {"prev_trip", "layover_in_s"}.issubset(plan):
        raise ValueError("plan wymaga rzeczywistych poprzedników bloków")
    ordered = plan.sort_values(["service_date", "trip_id", "arr_s", "dep_s"])
    trips = ["service_date", "trip_id"]
    first = ordered.groupby(trips, sort=False).head(1)
    last = ordered.groupby(trips, sort=False).tail(1)
    extra = ["vehicle_id"] if require_same_vehicle else []
    starts = first.merge(
        values[KEY + ["dep_delay_s"] + extra], on=KEY, validate="one_to_one"
    )
    ends = last[KEY].merge(
        values[KEY + ["arr_delay_s"] + extra], on=KEY, validate="one_to_one"
    )
    ends = ends.rename(
        columns={
            "trip_id": "prev_trip",
            "stop_sequence": "prev_sequence",
            "arr_delay_s": "end_delay_s",
            "vehicle_id": "end_vehicle_id",
        }
    )
    pairs = starts.merge(ends, on=["service_date", "prev_trip"], validate="many_to_one")
    if require_same_vehicle:
        pairs = pairs.loc[
            pairs.vehicle_id.notna() & pairs.vehicle_id.eq(pairs.end_vehicle_id)
        ].copy()
    pairs = pairs.loc[
        np.isfinite(pairs.dep_delay_s)
        & np.isfinite(pairs.end_delay_s)
        & pairs.layover_in_s.ge(0)
    ].copy()
    pairs["reserve_s"] = pairs.layover_in_s
    # Dodatnia różnica oznacza spadek opóźnienia podczas postoju na pętli.
    pairs["absorption_s"] = pairs.end_delay_s - pairs.dep_delay_s
    return pairs
