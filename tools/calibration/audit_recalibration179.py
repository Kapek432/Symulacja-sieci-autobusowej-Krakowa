"""Ocenia zamrożony fit 179 na valid i zapisuje diagnostykę bez ponownego strojenia."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY, summarize, summarize_canonical
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import simulate


def support_days(support, days):
    """Ogranicza ustalone wsparcie do wskazanych dni bez zmiany filtrów.

    Args:
        support: Wsparcie zweryfikowanej partycji valid.
        days: Daty należące do tej partycji.

    Returns:
        Wsparcie kohorty, z zachowaniem ustawień statystyk.
    """
    return replace(
        support,
        observed=support.observed.loc[support.observed.service_date.isin(days)],
        segments=support.segments.loc[support.segments.service_date.isin(days)],
        loops=support.loops.loc[support.loops.service_date.isin(days)],
    )


def chronology(events):
    """Liczy naruszenia chronologii i odcinki równe technicznemu minimum 1 s.

    Args:
        events: Pełny wynik symulacji 179 w kolejności dowolnej.

    Returns:
        Liczniki dla odcinków, postojów i sąsiednich kursów wybranego bloku.
    """
    ordered = events.sort_values(["service_date", "trip_id", "stop_sequence"])
    trips = ordered.groupby(["service_date", "trip_id"], sort=False)
    travel = trips.arr_ts.shift(-1) - ordered.dep_ts
    travel = travel.dropna()
    blocks = trips.agg(
        vehicle=("vehicle_id", "first"),
        planned=("dep_s", "first"),
        start=("dep_ts", "first"),
        end=("arr_ts", "last"),
    ).reset_index()
    blocks = blocks.sort_values(["service_date", "vehicle", "planned", "trip_id"])
    next_start = blocks.groupby(["service_date", "vehicle"]).start.shift(-1)
    # Epoki zapisane w float mają dokładność około 2.4e-7 s w tych datach.
    tolerance = 1e-6
    return {
        "segments": len(travel),
        "minimum_travel_s": float(travel.min()),
        "below_1s": int(travel.lt(1 - tolerance).sum()),
        "at_1s": int(np.isclose(travel, 1, atol=tolerance, rtol=0).sum()),
        "negative_dwell": int(ordered.dep_ts.lt(ordered.arr_ts - tolerance).sum()),
        "block_pairs": int(next_start.notna().sum()),
        "block_overlap": int(next_start.lt(blocks.end - tolerance).sum()),
    }


def distributions(events, support):
    """Opisuje opóźnienia na tych samych dobrych kluczach obserwacji.

    Args:
        events: Zdarzenia jednego wariantu lub kanoniczne obserwacje.
        support: Ustalone wsparcie odcinków i pętli danej kohorty.

    Returns:
        Kwantyle opóźnień i przyrostów oraz statystyki par pętli w jednostkach S.
    """
    keys = support.observed.loc[np.isfinite(support.observed.arr_delay_s), KEY]
    matched = keys.merge(events, on=KEY, validate="one_to_one")
    if len(matched) != len(keys):
        raise ValueError("wariant utracił dobre klucze obserwacji")
    values = matched.arr_delay_s
    summary = summarize_canonical(events, support)
    return {
        "n_arrivals": len(values),
        "delay_quantiles_s": {
            str(q): float(values.quantile(q)) for q in [0.1, 0.5, 0.9, 0.95, 0.99]
        },
        "delay_mean_s": float(values.mean()),
        "p_delay_over_300s": float(values.gt(300).mean()),
        "features": json.loads(summary.reset_index().to_json(orient="records")),
    }


def evaluate(root, fit, output):
    """Audytuje raz wybrany model z niezależnymi seedami Monte Carlo.

    Args:
        root: Katalog lokalnego eksperymentu z migawką valid.
        fit: Wybrany katalog dopasowania na calib.
        output: Nowy katalog wyników audytu; istniejący nie jest nadpisywany.

    Returns:
        Podsumowanie kohort, niepewności Monte Carlo i kontroli chronologii.
    """
    if output.exists():
        raise ValueError("audyt jest niezmienny; wybierz nowy output")
    output.mkdir(parents=True)
    snapshot = root / "calib/179-chronological-20261027-v1"
    training = verify_snapshot(snapshot)["metadata"]
    valid_path = root / "validation"
    valid_meta = verify_snapshot(valid_path)["metadata"]
    context = CalibrationContext.load(valid_path, ["179"], partition="valid")
    frozen = verify_snapshot(fit / "prepared")
    if frozen["metadata"]["contract"]["snapshot_sha256"] != sha256(
        snapshot / "snapshot.json"
    ):
        raise ValueError("fit pochodzi z innej migawki treningowej")
    if sha256(fit / "best.yaml") != sha256(valid_path / "best.yaml"):
        raise ValueError("model audytu różni się od modelu zamrożonej walidacji")
    objective = FrozenObjective(
        pd.read_parquet(fit / "prepared/objective.parquet").set_index("feature")
    )
    all_days = training["split"]["valid"]
    cohorts = {
        "valid_all": all_days,
        "valid_historical": [d for d in all_days if d < "2026-10-26"],
        "valid_new": [d for d in all_days if d >= "2026-10-26"],
    }
    models = {
        "baseline": load_sim_config(snapshot / "sim.yaml"),
        "fitted": load_sim_config(fit / "best.yaml"),
    }
    if any(config.model.min_travel_s != 1 for config in models.values()):
        raise ValueError("audyt 179 wymaga wariantu z minimum 1 s")
    seeds = [404, 505, 606, 707, 808, 909, 1010, 1111, 1212, 1313]
    rows, engine_checks = [], []
    for variant, config in models.items():
        for seed in seeds:
            frames = []
            for day, network in context.networks.items():
                events, _ = simulate(
                    network,
                    config,
                    ["179"],
                    "audit66",
                    context.day_seed(seed, day),
                    "fast",
                    context.end_delays[day],
                )
                frames.append(events)
            events = pd.concat(frames, ignore_index=True)
            events.to_parquet(output / f"{variant}-s{seed}.parquet", index=False)
            for cohort, days in cohorts.items():
                support = support_days(context.support, days)
                selected = events.loc[events.service_date.isin(days)]
                summary = summarize(selected, support, source="sim")
                observed = summarize_canonical(support.observed, support)
                ref = objective.features.copy()
                ref["value"] = observed.value.reindex(ref.index)
                comparable = np.isfinite(ref.value).all()
                try:
                    score = (
                        FrozenObjective(ref).distance(summary) if comparable else None
                    )
                except ValueError:
                    score = None
                rows.append(
                    {
                        "variant": variant,
                        "seed": seed,
                        "cohort": cohort,
                        "days": days,
                        "distance": score,
                        "chronology": chronology(selected),
                        "distribution": distributions(selected, support),
                    }
                )
        # Równoważność na nowym dniu valid, bez zmiany seedu między silnikami.
        day = max(all_days)
        network = context.networks[day]
        args = (network, config, ["179"], "engines66", 0)
        fast, _ = simulate(*args, "fast", context.end_delays[day])
        simpy, _ = simulate(*args, "simpy", context.end_delays[day])
        difference = float(np.abs(fast.arr_ts - simpy.arr_ts).max())
        if difference > 1e-6:
            raise ValueError("rozbieżność silników przekracza tolerancję epoki")
        engine_checks.append(
            {
                "variant": variant,
                "day": day,
                "seed": 0,
                "max_timestamp_difference_s": difference,
            }
        )
    training_context = CalibrationContext.load(snapshot, ["179"])
    training_chronology = []
    for variant, config in models.items():
        for seed in [101, 202, 303]:
            frames = []
            for day, network in training_context.networks.items():
                events, _ = simulate(
                    network,
                    config,
                    ["179"],
                    "audit66calib",
                    context.day_seed(seed, day),
                    "fast",
                    training_context.end_delays[day],
                )
                frames.append(events)
            training_chronology.append(
                {
                    "variant": variant,
                    "seed": seed,
                    "chronology": chronology(pd.concat(frames, ignore_index=True)),
                }
            )
    uncertainty = {}
    for cohort in cohorts:
        a = [
            r["distance"]
            for r in rows
            if r["cohort"] == cohort and r["variant"] == "baseline"
        ]
        b = [
            r["distance"]
            for r in rows
            if r["cohort"] == cohort and r["variant"] == "fitted"
        ]
        if any(value is None for value in a + b):
            uncertainty[cohort] = {"status": "incomplete_objective"}
            continue
        difference = np.asarray(b) - np.asarray(a)
        # Losowanie obejmuje tylko replikacje symulacji, nie dni ani parametry.
        draws = np.random.default_rng(1660).choice(difference, (2000, len(seeds)))
        uncertainty[cohort] = {
            "baseline_mean_distance": float(np.mean(a)),
            "fitted_mean_distance": float(np.mean(b)),
            "mean_fitted_minus_baseline": float(difference.mean()),
            "paired_mc_bootstrap_95": np.quantile(
                draws.mean(axis=1), [0.025, 0.975]
            ).tolist(),
        }
    result = {
        "training_snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "fit_prepared_sha256": sha256(fit / "prepared/snapshot.json"),
        "best_model_sha256": sha256(fit / "best.yaml"),
        "fit_contract": frozen["metadata"]["contract"],
        "primary_validation": valid_meta["report"],
        "observed": {
            name: distributions(
                support_days(context.support, days).observed,
                support_days(context.support, days),
            )
            for name, days in cohorts.items()
        },
        "mc_uncertainty": uncertainty,
        "training_chronology": training_chronology,
        "engine_equivalence": engine_checks,
        "replications": rows,
    }
    (output / "summary.json").write_text(json.dumps(result, indent=2, allow_nan=False))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--fit", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    evaluate(args.root, args.fit, args.output)
