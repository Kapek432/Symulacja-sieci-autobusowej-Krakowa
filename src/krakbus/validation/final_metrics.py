"""Błąd średniej prognozy i błędy poszczególnych przebiegów na wspólnych przyjazdach."""

import numpy as np
import pandas as pd

from krakbus.calib.summary import KEY


def score_arrivals(
    observed: pd.DataFrame, predicted: pd.DataFrame, seeds: list[int]
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Porównuje jeden wariant modelu z tym samym zbiorem przyjazdów GPS.

    Args:
        observed: Poprawne przyjazdy z unikalnym kluczem zdarzenia, route_id
            oraz arr_delay_s w sekundach.
        predicted: Prognozy z tym kluczem, replication i arr_delay_s w sekundach.
        seeds: Oczekiwane numery replikacji.

    Returns:
        Dwie tabele z n, MAE, RMSE i średnim błędem ze znakiem w sekundach,
        według doby i linii. Pierwsza ocenia średnią prognozę dla każdego
        zdarzenia. Druga zachowuje każdy przebieg osobno.

    Raises:
        ValueError: Pusta próba, duplikaty, niezgodne replikacje lub brak
            skończonej prognozy dla dowolnego przyjazdu GPS.
    """
    if observed.empty or observed.duplicated(KEY).any():
        raise ValueError("wymagana niepusta próba unikalnych przyjazdów GPS")
    if (
        not seeds
        or len(set(seeds)) != len(seeds)
        or set(predicted.replication) != set(seeds)
    ):
        raise ValueError("niezgodne replikacje prognozy")
    if predicted.duplicated(KEY + ["replication"]).any():
        raise ValueError("powtórzone klucze prognozy")
    obs = observed[KEY + ["route_id", "arr_delay_s"]]
    pred = predicted[KEY + ["replication", "arr_delay_s"]]
    paired = obs.merge(pred, on=KEY, how="left", suffixes=("_gps", "_pred"))
    if (
        len(paired) != len(obs) * len(seeds)
        or not np.isfinite(
            paired[["arr_delay_s_gps", "arr_delay_s_pred"]].to_numpy(dtype=float)
        ).all()
    ):
        raise ValueError("niekompletne przyjazdy lub prognozy")
    # Każde zdarzenie występuje co najwyżej raz na seed, więc kontrola liczności
    # całej próby wystarcza do wykrycia brakującej replikacji przyjazdu.
    paired["error"] = paired.arr_delay_s_pred - paired.arr_delay_s_gps
    mean = paired.groupby(KEY + ["route_id"], as_index=False).error.mean()

    def aggregate(frame, keys):
        scores = (
            frame.assign(absolute=frame.error.abs(), squared=frame.error.pow(2))
            .groupby(keys, as_index=False)
            .agg(
                n=("error", "size"),
                mae_s=("absolute", "mean"),
                mse_s2=("squared", "mean"),
                bias_s=("error", "mean"),
            )
        )
        scores["rmse_s"] = np.sqrt(scores.pop("mse_s2"))
        return scores

    labels = ["service_date", "route_id"]
    return aggregate(mean, labels), aggregate(paired, labels + ["replication"])
