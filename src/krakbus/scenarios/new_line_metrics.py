"""Miary bezpośrednich relacji oraz sparowane różnice z równą wagą dni."""

import numpy as np
import pandas as pd


def score_direct_relations(
    plan: pd.DataFrame,
    events: pd.DataFrame,
    relations: tuple[tuple[str, str], ...],
    window_s: tuple[float, float],
) -> pd.DataFrame:
    """Mierzy ofertę obsługującą oba słupki we właściwej kolejności.

    Args:
        plan: Plan z trip_id, stop_sequence i stop_id, unikalny klucz zdarzenia.
        events: Te same klucze oraz dep_s [s doby], planowe lub zrealizowane.
        relations: Skierowane pary słupków; nazwy nie zastępują identyfikatorów.
        window_s: Półotwarte okno odjazdów na źródle [s doby].

    Returns:
        Ramka relation/from_stop/to_stop, n_departures/n_headways, coverage_* [s],
        W_s, mean_headway_s, p90_headway_s i populacyjny CV. W wykorzystuje
        wyłącznie pełne odstępy w oknie; brak odstępu oznacza NaN.

    Raises:
        ValueError: Powtórzone klucze, niefinitywne czasy albo niespójne okno.
    """
    keys = ["trip_id", "stop_sequence"]
    if (
        plan.duplicated(keys).any()
        or events.duplicated(keys).any()
        or window_s[1] <= window_s[0]
    ):
        raise ValueError("niepoprawna kohorta OD")
    p = plan[keys + ["stop_id"]].merge(
        events[keys + ["dep_s"]], on=keys, validate="one_to_one", how="left"
    )
    if not np.isfinite(p.dep_s.to_numpy(float)).all():
        raise ValueError("brak skończonego czasu zdarzenia")
    result = []
    for source, dest in relations:
        ends = p.loc[p.stop_id.eq(dest)].groupby("trip_id").stop_sequence.max()
        chosen = p.loc[p.stop_id.eq(source) & p.stop_sequence.lt(p.trip_id.map(ends))]
        departures = np.sort(
            chosen.loc[
                chosen.dep_s.ge(window_s[0]) & chosen.dep_s.lt(window_s[1]), "dep_s"
            ].to_numpy(float)
        )
        gaps = np.diff(departures)
        mean = float(gaps.mean()) if len(gaps) else np.nan
        span = float(gaps.sum()) if len(gaps) else 0.0
        result.append(
            {
                "relation": f"{source}>{dest}",
                "from_stop": source,
                "to_stop": dest,
                "n_departures": len(departures),
                "n_headways": len(gaps),
                "coverage_start_s": float(departures[0]) if len(gaps) else np.nan,
                "coverage_end_s": float(departures[-1]) if len(gaps) else np.nan,
                "coverage_s": span,
                "W_s": float(gaps @ gaps / (2 * span)) if span > 0 else np.nan,
                "mean_headway_s": mean,
                "p90_headway_s": float(np.quantile(gaps, 0.9)) if len(gaps) else np.nan,
                "CV": float(gaps.std() / mean)
                if len(gaps) >= 2 and mean > 0
                else np.nan,
            }
        )
    return pd.DataFrame(result)


def paired_new_line_summary(
    metrics: pd.DataFrame, *, resamples: int, seed: int
) -> pd.DataFrame:
    """Oblicza efekty względem baseline i CI całych sparowanych replikacji.

    Args:
        metrics: Wiersz day/rep/offer/model/headway_s/relation i liczbowe metryki.
            Baseline wymagany dla każdego klucza. Brak wartości nie jest zerem.
        resamples: Dodatnia liczba bootstrapów wewnątrz dni.
        seed: Ziarno wspólnego wyboru replikacji dla metryk tej samej kohorty.

    Returns:
        Efekt i 95% CI, z liczbą dni pełnego wsparcia i par dla każdej metryki.
        Brak choć jednego dnia wsparcia oznacza NaN efektu, zamiast zmiany wag.

    Raises:
        ValueError: Powtórzone jednostki albo brak baseline.
    """
    groups = ["model", "headway_s", "relation"]
    identity = ["day", "rep", "offer", *groups]
    if metrics.duplicated(identity).any() or resamples < 1:
        raise ValueError("niepoprawne jednostki bootstrapu")
    numeric = [
        c
        for c in metrics.select_dtypes(include="number").columns
        if c not in ["rep", "headway_s"]
    ]
    result = []
    for labels, frame in metrics.groupby(groups, sort=True, dropna=False):
        baseline = frame.loc[frame.offer.eq("baseline")].set_index(["day", "rep"])
        if baseline.empty:
            raise ValueError("brak baseline")
        days = sorted(frame.day.unique())
        for offer, variant in frame.loc[~frame.offer.eq("baseline")].groupby("offer"):
            v = variant.set_index(["day", "rep"])
            if not v.index.equals(baseline.index):
                v = v.reindex(baseline.index)
            delta = v[numeric] - baseline[numeric]
            rng = np.random.default_rng(seed)
            # Jedno losowanie jednostek wspólne dla wszystkich metryk zachowuje pary.
            boot = []
            for day in days:
                values = delta.xs(day, level="day").to_numpy(float)
                picks = rng.integers(0, len(values), size=(resamples, len(values)))
                boot.append(values[picks].mean(axis=1))
            effects = delta.groupby(level="day").mean().reindex(days)
            # Nie wolno pominąć brakującej replikacji przez domyślne skipna.
            complete = (
                delta.notna().groupby(level="day").all().reindex(days, fill_value=False)
            )
            avg = effects.mean(axis=0)
            samples = np.mean(boot, axis=0)
            for j, metric in enumerate(numeric):
                supported = bool(complete[metric].all())
                low, high = (
                    np.quantile(samples[:, j], [0.025, 0.975])
                    if supported
                    else (np.nan, np.nan)
                )
                result.append(
                    dict(zip(groups, labels, strict=True))
                    | {
                        "offer": offer,
                        "metric": metric,
                        "delta": float(avg[metric]) if supported else np.nan,
                        "ci_low": float(low),
                        "ci_high": float(high),
                        "n_days_supported": int(complete[metric].sum()),
                        "n_pairs": int(delta[metric].notna().sum()),
                    }
                )
    return pd.DataFrame(result)
