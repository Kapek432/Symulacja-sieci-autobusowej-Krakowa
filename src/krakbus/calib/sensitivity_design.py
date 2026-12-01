"""Morris w jednostkowych współrzędnych granic fitu, bez imputowania braków."""

import numpy as np
import pandas as pd
from SALib.analyze.morris import analyze
from SALib.sample.morris import sample


def design(bounds, options):
    """Generuje trajektorie Morrisa w jednostkowej przestrzeni parametrów.

    Args:
        bounds: Granice low/high parametrów i opcjonalna flaga log.
        options: Ustawienia projektu i progów diagnostycznych.

    Returns:
        Uporządkowane nazwy parametrów i macierz punktów [0, 1].

    Raises:
        ValueError: Niepoprawny projekt Morrisa.
    """
    if (
        not bounds
        or options["trajectories"] < 2
        or options["levels"] < 4
        or options["levels"] % 2
        or options["bootstrap_resamples"] < 2
        or not 0 < options["confidence"] < 1
    ):
        raise ValueError("niepoprawny projekt Morrisa")
    names = sorted(bounds)
    # Sprawdzamy ograniczenia fizyczne przed wyznaczeniem punktów eksperymentu.
    physical_values(names, np.zeros(len(names)), bounds)
    problem = {
        "num_vars": len(names),
        "names": names,
        "bounds": [[0.0, 1.0]] * len(names),
    }
    # Każda trajektoria zmienia jedną współrzędną naraz w skali [0, 1].
    # Efekty dotyczą tych granic i transformacji, a nie uniwersalnej ważności parametru.
    x = sample(
        problem,
        options["trajectories"],
        num_levels=options["levels"],
        seed=options["design_seed"],
    )
    return names, x


def physical_values(names, point, bounds):
    """Przelicza współrzędne jednostkowe na fizyczne wartości parametrów.

    Args:
        names: Nazwy parametrów w kolejności kolumn projektu.
        point: Wektor współrzędnych parametrów w [0, 1].
        bounds: Granice low/high parametrów i opcjonalna flaga log.

    Returns:
        Słownik wartości z interpolacją liniową lub logarytmiczną.

    Raises:
        ValueError: Niepoprawne współrzędne projektu; niepoprawne granice; log wymaga
            dodatnich granic.
    """
    point = np.asarray(point, dtype=float)
    if (
        set(names) != set(bounds)
        or len(names) != len(bounds)
        or point.shape != (len(names),)
        or not np.isfinite(point).all()
        or (point < 0).any()
        or (point > 1).any()
    ):
        raise ValueError("niepoprawne współrzędne projektu")
    values = {}
    for name, position in zip(names, point):
        b = bounds[name]
        low, high = b["low"], b["high"]
        if not np.isfinite([low, high]).all() or not low < high:
            raise ValueError("niepoprawne granice")
        if b.get("log", False):
            if low <= 0:
                raise ValueError("log wymaga dodatnich granic")
            # Równe kroki jednostkowe oznaczają równe ilorazy w przestrzeni logarytmicznej.
            value = np.exp(np.log(low) + position * (np.log(high) - np.log(low)))
        else:
            value = low + position * (high - low)
        values[name] = float(np.clip(value, low, high))
    return values


def local_bounds(bounds, center, radius):
    """Wyznacza lokalne granice w pierwotnych współrzędnych jednostkowych.

    Granice logarytmiczne zachowują interpolację w skali logarytmicznej.

    Args:
        bounds: Granice low/high parametrów i opcjonalna flaga log.
        center: Fizyczne wartości parametrów środka otoczenia.
        radius: Promień otoczenia w jednostkowych współrzędnych, pomiędzy 0 a 0.5.

    Returns:
        Granice fizyczne otoczenia; parametry logarytmiczne zachowują tę skalę.

    Raises:
        ValueError: Niepoprawny promień lub środek otoczenia; środek poza granicami.
    """
    if not np.isfinite(radius) or not 0 < radius < 0.5 or set(center) != set(bounds):
        raise ValueError("niepoprawny promień lub środek otoczenia")
    names = sorted(bounds)
    physical_values(names, np.zeros(len(names)), bounds)
    intervals = {}
    for name in names:
        b = bounds[name]
        low, high, value = b["low"], b["high"], center[name]
        if not np.isfinite(value) or not low <= value <= high:
            raise ValueError("środek poza granicami")
        if b.get("log", False):
            position = (np.log(value) - np.log(low)) / (np.log(high) - np.log(low))
        else:
            position = (value - low) / (high - low)
        intervals[name] = (max(0.0, position - radius), min(1.0, position + radius))
    lows = physical_values(names, [intervals[n][0] for n in names], bounds)
    highs = physical_values(names, [intervals[n][1] for n in names], bounds)
    return {n: {**bounds[n], "low": lows[n], "high": highs[n]} for n in names}


def outputs(simulated, features):
    """Rozkłada błąd modelu na odległość, rodziny i podpisane reszty cech.

    Args:
        simulated: Tabela statystyk z kolumną value i indeksem nazw cech.
        features: Tabela cech indeksowana nazwą, ze skalami i wagami z calib.

    Returns:
        Nazwy wyjść i wektor: odległość, wkłady rodzin, reszty znormalizowane.

    Raises:
        ValueError: Duplikaty cech; brak aktywnej cechy.
    """
    if simulated.index.has_duplicates:
        raise ValueError("duplikaty cech")
    values = simulated.value.reindex(features.index).to_numpy(float)
    if not np.isfinite(values).all():
        raise ValueError("brak aktywnej cechy")
    # Podpisane reszty zachowują kierunek błędu, choć scalar distance sumuje ich moduły.
    z = (values - features.value.to_numpy()) / features.scale.to_numpy()
    contribution = np.abs(z) * features.weight.to_numpy()
    families = sorted(features.family.unique())
    return (
        ["distance"]
        + [f"family/{f}" for f in families]
        + [f"feature/{f}" for f in features.index],
        np.r_[
            contribution.sum(),
            [contribution[features.family.eq(f)].sum() for f in families],
            z,
        ],
    )


def analyze_outputs(names, x, y, output_names, options):
    """Wyznacza efekty elementarne Morrisa dla kompletnego projektu.

    Args:
        names: Nazwy parametrów w kolejności kolumn projektu.
        x: Macierz punktów projektu w kolejności oceny.
        y: Macierz wyników projektu, wiersze odpowiadają x.
        output_names: Nazwy wyjść odpowiadające kolumnom wyników.
        options: Ustawienia projektu i progów diagnostycznych.

    Returns:
        Tabela mu, mu_star, sigma i mu_star_conf według parametru i wyjścia.

    Raises:
        ValueError: Niekompletny projekt Morrisa; nie pomijamy punktów/cech.
    """
    x, y = np.asarray(x, float), np.asarray(y, float)
    expected = options["trajectories"] * (len(names) + 1)
    if (
        x.shape != (expected, len(names))
        or y.shape != (expected, len(output_names))
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
    ):
        raise ValueError("niekompletny projekt Morrisa; nie pomijamy punktów/cech")
    problem = {
        "num_vars": len(names),
        "names": names,
        "bounds": [[0.0, 1.0]] * len(names),
    }
    rows = []
    for j, output in enumerate(output_names):
        # mu_star mierzy wielkość efektu; sigma miesza nieliniowość i interakcje.
        # Przedział bootstrapowy efektu nie jest przedziałem ufności parametru modelu.
        result = analyze(
            problem,
            x,
            y[:, j],
            num_levels=options["levels"],
            num_resamples=options["bootstrap_resamples"],
            conf_level=options["confidence"],
            seed=options["bootstrap_seed"],
        )
        for i, name in enumerate(names):
            rows.append(
                {
                    "parameter": name,
                    "output": output,
                    **{
                        key: float(result[key][i])
                        for key in ["mu", "mu_star", "sigma", "mu_star_conf"]
                    },
                }
            )
    return pd.DataFrame(rows)
