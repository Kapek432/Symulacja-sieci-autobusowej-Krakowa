"""Metryki na z góry ustalonym wspólnym wsparciu obserwacji."""

import numpy as np
import pandas as pd

from krakbus.calib.loo_metrics import compare_events, headway_pairs, slopes
from krakbus.calib.summary import KEY
from krakbus.validation.loops import loop_pairs
from krakbus.validation.protocol import Protocol


def _correlation(pairs, min_n):
    if len(pairs) < min_n:
        return np.nan, "insufficient_pairs"
    if pairs.arr_delay_s.std() == 0 or pairs.prev_delay.std() == 0:
        return np.nan, "constant"
    return float(pairs.arr_delay_s.corr(pairs.prev_delay)), "ok"


def score(
    plan: pd.DataFrame,
    observed: pd.DataFrame,
    predictions: pd.DataFrame,
    protocol: Protocol,
) -> dict[str, pd.DataFrame]:
    """Ocenia warianty na identycznym wsparciu obserwacji dla każdej replikacji.

    Args:
        plan: Plan GTFS z kluczem (`service_date`, `trip_id`, `stop_sequence`), czasami
            `arr_s`/`dep_s` w sekundach doby GTFS i metadanymi linii.
        observed: Obserwowane zdarzenia z kluczem (`service_date`, `trip_id`,
            `stop_sequence`) i opóźnieniami w sekundach.
        predictions: Predykcje zdarzeń z kluczem przystankowym oraz `variant`, `cohort`,
            `model_mode` i `replication`; opóźnienia w sekundach.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.

    Returns:
        Tabele `metrics`, `positions`, `hours`, `slopes`, `pairs`, `mc` i `loops`; brak
        danych daje puste ramki. Opóźnienia i ich błędy są w sekundach, korelacje bez
        jednostki.

    Raises:
        ValueError: Gdy brakuje wariantu, seeda lub wymaganego klucza albo etykiety
            kohort i trybu są niezgodne.
    """
    quality_observed = observed
    observed = observed.loc[np.isfinite(observed.arr_delay_s)].copy()
    if predictions.empty:
        if not observed.empty:
            raise ValueError("brak predykcji")
        return {
            name: pd.DataFrame()
            for name in (
                "metrics",
                "positions",
                "hours",
                "slopes",
                "pairs",
                "mc",
                "loops",
            )
        }
    required = set(protocol.variants)
    if required - set(predictions.variant):
        raise ValueError("brak wariantu predykcji")
    if set(predictions.model_mode) != {protocol.model_mode}:
        raise ValueError("niezgodny tryb modelu")
    for cohort, days in protocol.cohorts:
        if observed.service_date.isin(days).any():
            present = set(predictions.loc[predictions.cohort.eq(cohort), "variant"])
            if required - present:
                raise ValueError("brak predykcji wariantu dla kohorty")
    for cohort, pred in predictions.groupby("cohort"):
        days = dict(protocol.cohorts).get(cohort)
        if days is None or not pred.service_date.isin(days).all():
            raise ValueError("niezgodne dni kohorty predykcji")
    tables = {
        name: []
        for name in ("metrics", "positions", "hours", "slopes", "pairs", "mc", "loops")
    }
    for (variant, cohort, mode), pred in predictions.groupby(
        ["variant", "cohort", "model_mode"], sort=True
    ):
        days = dict(protocol.cohorts)[cohort]
        obs = observed.loc[observed.service_date.isin(days)]
        local_plan = plan.loc[plan.service_date.isin(days)]
        if obs.empty:
            continue
        for day in days:
            if obs.service_date.eq(day).any() and set(
                pred.loc[pred.service_date.eq(day), "replication"]
            ) != set(protocol.seeds):
                raise ValueError("brak wymaganej replikacji")
        for seed in protocol.seeds:
            keys = pd.MultiIndex.from_frame(pred.loc[pred.replication.eq(seed), KEY])
            if not pd.MultiIndex.from_frame(obs[KEY]).isin(keys).all():
                raise ValueError("brak predykcji na wymaganym wsparciu")
        result, bins, hourly, pairs = compare_events(
            local_plan, obs, pred, min_n=protocol.min_n
        )
        labels = {"variant": variant, "cohort": cohort, "model_mode": mode}
        id_cols = ["service_date", "route_id", "n", "n_replications"]
        metrics = result.melt(id_vars=id_cols, var_name="metric", value_name="value")
        metrics["status"] = np.where(metrics.n.ge(protocol.min_n), "ok", "low_n")
        tables["metrics"].append(metrics.assign(**labels))
        tables["positions"].append(bins.assign(**labels))
        tables["hours"].append(hourly.assign(**labels))
        tables["slopes"].append(slopes(bins, 5).assign(**labels))
        tables["pairs"].append(pairs.assign(**labels))
        reference = loop_pairs(
            local_plan,
            quality_observed.loc[quality_observed.service_date.isin(days)],
            require_same_vehicle=True,
        )
        tables["loops"].append(
            reference.assign(source="observed", replication=-1, **labels)
        )
        for seed, replica in pred.groupby("replication"):
            candidate = loop_pairs(local_plan, replica)
            # Wsparcie ustalają obserwowane końce i początki kursów, wspólne dla wszystkich seedów.
            candidate = candidate.merge(reference[KEY], on=KEY, validate="one_to_one")
            if len(candidate) != len(reference):
                raise ValueError("utrata wymaganej pary pętli w predykcji")
            tables["loops"].append(
                candidate.assign(source="simulated", replication=seed, **labels)
            )
        correlations, mc = [], []
        replica_pairs = {
            seed: headway_pairs(local_plan, replica)
            for seed, replica in pred.groupby("replication")
        }
        for (day, route), group in obs.groupby(["service_date", "route_id"]):
            selected = pairs.loc[pairs.service_date.eq(day) & pairs.route_id.eq(route)]
            observed_r, obs_status = _correlation(selected, protocol.min_n)
            sim_r, seed_means = [], []
            for seed in protocol.seeds:
                replica = pred.loc[pred.replication.eq(seed)]
                keys = group[KEY]
                vals = keys.merge(replica, on=KEY, validate="one_to_one")
                seed_means.append(float(vals.arr_delay_s.mean()))
                sim_pairs = replica_pairs[seed]
                sim_pairs = sim_pairs.merge(
                    selected[KEY], on=KEY, validate="one_to_one"
                )
                value, _ = _correlation(sim_pairs, protocol.min_n)
                sim_r.append(value)
            valid = np.isfinite(sim_r)
            # Brak korelacji choćby jednej replikacji pozostaje jawny; nie uśredniamy lepszej podpróby.
            mean_r = float(np.mean(sim_r)) if valid.all() else np.nan
            common = dict(service_date=day, route_id=route, n=len(selected), **labels)
            correlations.extend(
                [
                    dict(
                        **common,
                        metric="observed_successive_course_r",
                        value=observed_r,
                        status=obs_status,
                    ),
                    dict(
                        **common,
                        metric="successive_course_r",
                        value=mean_r,
                        status="ok"
                        if valid.all()
                        else obs_status
                        if obs_status != "ok"
                        else "undefined_simulation",
                    ),
                ]
            )
            mc.append(
                dict(
                    service_date=day,
                    route_id=route,
                    **labels,
                    mc_sd_mean_delay_s=float(np.std(seed_means, ddof=1))
                    if len(seed_means) > 1
                    else np.nan,
                    n_replications=len(seed_means),
                )
            )
        tables["metrics"].append(pd.DataFrame(correlations))
        tables["mc"].append(pd.DataFrame(mc))
    return {
        name: pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        for name, frames in tables.items()
    }
