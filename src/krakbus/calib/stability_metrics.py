"""Diagnostyka powtarzalności optymalizacji; bez wnioskowania o CI parametrów."""

import json

import numpy as np
import pandas as pd


def incumbent_curve(trials: pd.DataFrame) -> pd.DataFrame:
    """Odtwarza najlepszą osiągniętą odległość po każdej próbie Optuny.

    Args:
        trials: Łączny budżet prób, obejmujący baseline.

    Returns:
        Tabela numeru próby od 1 i najlepszego skończonego wyniku.

    Raises:
        ValueError: Nieciągła lub powtórzona historia trialów; niezakończone badanie;
            brak poprawnego baseline lub niepoprawna odległość.
    """
    t = trials.sort_values("number").copy()
    if not np.array_equal(t.number.to_numpy(), np.arange(len(t))):
        raise ValueError("nieciągła lub powtórzona historia trialów")
    if t.empty or t.state.isin(["RUNNING", "WAITING"]).any():
        raise ValueError("niezakończone badanie")
    values = pd.to_numeric(t.value, errors="coerce")
    complete = t.state.eq("COMPLETE")
    if (
        not complete.iloc[0]
        or not np.isfinite(values[complete]).all()
        or values[complete].lt(0).any()
    ):
        raise ValueError("brak poprawnego baseline lub niepoprawna odległość")
    incumbent = np.minimum.accumulate(np.where(complete, values, np.inf))
    return pd.DataFrame({"trial": t.number.to_numpy() + 1, "best": incumbent})


def budget_diagnostics(curve, budgets, late_window):
    """Mierzy poprawę najlepszego wyniku dla zadanych budżetów prób.

    Args:
        curve: Tabela trial/best z najlepszym wynikiem po każdej próbie.
        budgets: Budżety prób porównywane na wspólnym zakresie historii.
        late_window: Długość końcowego okna prób do oceny poprawy.

    Returns:
        Wyniki budżetów, względna poprawa w końcowym oknie i liczba prób.

    Raises:
        ValueError: Niepoprawny budżet/okno; niepełny budżet porównania; budżet za
            krótki dla końcowego okna.
    """
    if late_window < 1 or not budgets or any(b < 1 for b in budgets):
        raise ValueError("niepoprawny budżet/okno")
    if max(budgets) > len(curve):
        raise ValueError("niepełny budżet porównania")
    final = max(budgets)
    if final <= late_window:
        raise ValueError("budżet za krótki dla końcowego okna")
    a, b = (
        float(curve.iloc[final - late_window - 1].best),
        float(curve.iloc[final - 1].best),
    )
    return {
        "budgets": {str(n): float(curve.iloc[n - 1].best) for n in budgets},
        "late_relative_improvement": (a - b) / max(abs(a), 1e-12),
        "total_attempts": len(curve),
    }


def parameter_diagnostics(values, bounds, boundary_fraction):
    """Porównuje rozrzut parametrów i bliskość granic w jednostkowej skali.

    Args:
        values: Lista słowników parametrów porównywanych modeli.
        bounds: Granice low/high parametrów i opcjonalna flaga log.
        boundary_fraction: Próg bliskości granicy w jednostkowej skali parametrów.

    Returns:
        Tabela zakresów fizycznych, względnych rozpiętości i flag granicznych.

    Raises:
        ValueError: Wymagane co najmniej dwa modele i poprawny próg granicy; różne
            klucze parametrów; parametry poza granicami; log granice wymagają dodatnich
            wartości.
    """
    if len(values) < 2 or not 0 <= boundary_fraction < 0.5:
        raise ValueError("wymagane co najmniej dwa modele i poprawny próg granicy")
    if any(set(v) != set(bounds) for v in values):
        raise ValueError("różne klucze parametrów")
    rows = []
    for name, bound in sorted(bounds.items()):
        raw = np.array([v[name] for v in values], dtype=float)
        low, high = bound["low"], bound["high"]
        if (
            not np.isfinite(raw).all()
            or not low < high
            or (raw < low).any()
            or (raw > high).any()
        ):
            raise ValueError("parametry poza granicami")
        if bound.get("log", False):
            if low <= 0:
                raise ValueError("log granice wymagają dodatnich wartości")
            pos = (np.log(raw) - np.log(low)) / (np.log(high) - np.log(low))
        else:
            pos = (raw - low) / (high - low)
        rows.append(
            {
                "parameter": name,
                "minimum": float(raw.min()),
                "maximum": float(raw.max()),
                "span_fraction": float(np.ptp(pos)),
                "near_boundary": bool(
                    (np.minimum(pos, 1 - pos) <= boundary_fraction).any()
                ),
                "global": not name.startswith("route."),
            }
        )
    return pd.DataFrame(rows)


def compatible_runs(records):
    """Sprawdza wspólny kontrakt badań i różne seedy samplera.

    Args:
        records: Manifesty porównywanych badań.

    Raises:
        ValueError: Wymagane co najmniej dwa badania; wymagane różne seedy samplera;
            nieporównywalny kontrakt lub objective settings.
    """
    if len(records) < 2:
        raise ValueError("wymagane co najmniej dwa badania")
    normalized, seeds = [], []
    for record in records:
        settings = record["settings"].copy()
        seeds.append(settings.pop("sampler_seed"))
        normalized.append(
            json.dumps(
                {"settings": settings, "contract": record["contract"]}, sort_keys=True
            )
        )
    if len(set(seeds)) != len(seeds):
        raise ValueError("wymagane różne seedy samplera")
    if len(set(normalized)) != 1:
        raise ValueError("nieporównywalny kontrakt lub objective settings")


def additional_seed_diagnostics(evaluations, baseline):
    """Wykrywa zmiany rankingu modeli i regresję zwycięzcy na nowych seedach.

    Args:
        evaluations: Wyniki modeli na seedach treningowych i dodatkowych.
        baseline: Odległość baseline na dodatkowych seedach albo None.

    Returns:
        Odwrócenia rankingu, sampler wybrany na treningu i flaga regresji.

    Raises:
        ValueError: Brak modeli do porównania.
    """
    if not evaluations:
        raise ValueError("brak modeli do porównania")
    selected = min(evaluations, key=lambda item: item["training_distance"])
    inversions = []
    for i, a in enumerate(evaluations):
        for b in evaluations[i + 1 :]:
            if (
                a["additional_seed_distance"] is not None
                and b["additional_seed_distance"] is not None
                and (a["training_distance"] - b["training_distance"])
                * (a["additional_seed_distance"] - b["additional_seed_distance"])
                < 0
            ):
                inversions.append([a["sampler_seed"], b["sampler_seed"]])
    selected_score = selected["additional_seed_distance"]
    regression = bool(
        baseline is not None
        and selected_score is not None
        and selected_score > baseline
    )
    return {
        "rank_inversions": inversions,
        "training_selected_sampler": selected["sampler_seed"],
        "selected_baseline_regression": regression,
    }
