"""Zamrożone na calib klucze, skale i wagi odległości S."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from krakbus.calib.summary import Support, summarize_canonical


@dataclass(frozen=True)
class FrozenObjective:
    features: pd.DataFrame
    excluded: pd.DataFrame | None = None

    def distance(self, simulated: pd.DataFrame) -> float:
        if simulated.index.has_duplicates:
            raise ValueError("duplikaty cech kandydata")
        values = simulated.value.reindex(self.features.index).to_numpy(float)
        if not np.isfinite(values).all():
            raise ValueError("brak aktywnej cechy lub niepoprawna replikacja kandydata")
        f = self.features
        return float(
            np.sum(
                f.weight.to_numpy()
                * np.abs((values - f.value.to_numpy()) / f.scale.to_numpy())
            )
        )


def resample_days(support: Support, days: list[str]) -> Support:
    """Losowanie całych dni z powtórzeniem, bez kolizji kluczy powielonego dnia."""

    def resample(table):
        return pd.concat(
            [
                table.loc[table.service_date.eq(day)].assign(
                    service_date=f"{day}#bootstrap{i}"
                )
                for i, day in enumerate(days)
            ],
            ignore_index=True,
        )

    return Support(
        resample(support.observed),
        resample(support.segments),
        resample(support.loops),
        support.settings,
        support.coverage,
    )


def freeze_objective(
    support: Support,
    *,
    n_bootstrap: int,
    seed: int,
    min_valid_fraction: float,
    scale_floors: dict[str, float],
    family_weights: dict[str, float],
) -> FrozenObjective:
    """Skala = SD bootstrapowych S; nie jest CI parametrów ani dzielnikiem sqrt(n)."""
    if n_bootstrap < 2 or not 0 < min_valid_fraction <= 1:
        raise ValueError("niepoprawna konfiguracja bootstrapu")
    if any(v <= 0 or not np.isfinite(v) for v in scale_floors.values()):
        raise ValueError("dolne granice skal muszą być dodatnie")
    if any(v <= 0 or not np.isfinite(v) for v in family_weights.values()):
        raise ValueError("wagi rodzin muszą być dodatnie")
    days = sorted(support.segments.service_date.unique())
    if len(days) < 2:
        raise ValueError("skale wymagają co najmniej dwóch dni calib")
    reference = summarize_canonical(support.observed, support)
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(n_bootstrap):
        boot = resample_days(
            support, rng.choice(days, len(days), replace=True).tolist()
        )
        draws.append(
            summarize_canonical(boot.observed, boot).value.reindex(reference.index)
        )
    bootstrap = pd.DataFrame(draws)
    reference["bootstrap_valid"] = bootstrap.notna().mean().reindex(reference.index)
    reference["scale"] = bootstrap.std(ddof=1).reindex(reference.index)
    reference["family"] = reference.index.str.split("/").str[0]
    active = (
        np.isfinite(reference.value)
        & reference.bootstrap_valid.ge(min_valid_fraction)
        & np.isfinite(reference.scale)
    )
    excluded = reference.loc[~active].copy()
    features = reference.loc[active].copy()
    if features.empty:
        raise ValueError("brak aktywnych cech objective")
    missing = set(features.family) - set(family_weights)
    if missing:
        raise ValueError(f"brak wag rodzin {missing}")
    floors = features.unit.map(scale_floors)
    if floors.isna().any():
        raise ValueError("brak dolnej granicy skali jednostki")
    features["scale"] = np.maximum(features.scale, floors)
    family_total = sum(family_weights[k] for k in features.family.unique())
    counts = features.groupby("family").family.transform("size")
    features["weight"] = features.family.map(family_weights) / family_total / counts
    return FrozenObjective(features, excluded)
