"""Zamrożone na calib klucze, skale i wagi odległości S."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from krakbus.calib.summary import Support, summarize_canonical


@dataclass(frozen=True)
class FrozenObjective:
    """Referencja i normalizacja funkcji celu zamrożone na danych calib.

    Attributes:
        features: Tabela indeksowana nazwą cechy z value, scale, weight, unit i family.
        excluded: Odrzucone cechy i ich diagnostyka bootstrapu albo None.
    """

    features: pd.DataFrame
    excluded: pd.DataFrame | None = None

    def distance(self, simulated: pd.DataFrame) -> float:
        """Oblicza ważoną sumę bezwzględnych, znormalizowanych rozbieżności.

        Args:
            simulated: Tabela statystyk z kolumną value i unikalnym indeksem nazw cech.

        Returns:
            Bezwymiarowa odległość od zamrożonej referencji obserwacyjnej.

        Raises:
            ValueError: Duplikaty cech kandydata; brak aktywnej cechy lub niepoprawna
                replikacja kandydata.
        """
        if simulated.index.has_duplicates:
            raise ValueError("duplikaty cech kandydata")
        values = simulated.value.reindex(self.features.index).to_numpy(float)
        if not np.isfinite(values).all():
            raise ValueError("brak aktywnej cechy lub niepoprawna replikacja kandydata")
        f = self.features
        # Skala usuwa jednostkę cechy, moduł zapobiega znoszeniu błędów, waga ustala wkład.
        return float(
            np.sum(
                f.weight.to_numpy()
                * np.abs((values - f.value.to_numpy()) / f.scale.to_numpy())
            )
        )


def resample_days(support: Support, days: list[str]) -> Support:
    """Buduje próbę całych dni z rozróżnieniem powtórzonych losowań.

    Losowanie całych dni z powtórzeniem, bez kolizji kluczy powielonego dnia.

    Args:
        support: Ustalone wsparcie obserwacji, odcinków i pętli.
        days: Daty dni; bootstrap dopuszcza powtórzenia.

    Returns:
        Wsparcie z syntetycznymi identyfikatorami dni, bez kolizji kluczy.
    """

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
    """Zamraża referencję, aktywne cechy, skale bootstrapowe i wagi rodzin.

    Skala to odchylenie standardowe statystyk z bootstrapu całych dni. Nie jest
    przedziałem ufności parametrów ani błędem standardowym dzielonym dodatkowo przez
    sqrt(n).

    Args:
        support: Ustalone wsparcie obserwacji, odcinków i pętli.
        n_bootstrap: Liczba replik bootstrapu całych dni, co najmniej dwa.
        seed: Nieujemny seed generatora losowego.
        min_valid_fraction: Minimalny udział poprawnych replik bootstrapu dla aktywnej
            cechy.
        scale_floors: Dodatnie dolne granice skal według jednostek cech.
        family_weights: Dodatnie względne wagi rodzin cech.

    Returns:
        Funkcja celu oraz tabela cech odrzuconych z powodu braku wsparcia.

    Raises:
        ValueError: Niepoprawna konfiguracja bootstrapu; dolne granice skal muszą być
            dodatnie; wagi rodzin muszą być dodatnie; skale wymagają co najmniej dwóch
            dni calib; brak aktywnych cech objective; brak wag rodzin wskazanego
            elementu; brak dolnej granicy skali jednostki.
    """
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
    # Zmienność dni opisuje rozrzut statystyk S; nie dzielimy jej przez sqrt(liczby dni).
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
    # Dzielnik liczebności utrzymuje łączną wagę rodziny niezależnie od liczby jej cech.
    features["weight"] = features.family.map(family_weights) / family_total / counts
    return FrozenObjective(features, excluded)
