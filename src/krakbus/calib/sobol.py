"""Warunkowe indeksy Sobola: pozostałe parametry modelu jawnie ustalone."""

import numpy as np
import pandas as pd
from SALib.analyze.sobol import analyze
from SALib.sample.sobol import sample

from krakbus.calib.sensitivity_design import physical_values


def _validate(options):
    n = options["base_samples"]
    if (
        type(n) is not int
        or n < 2
        or n & (n - 1)
        or options["bootstrap_resamples"] < 2
        or not 0 < options["confidence"] < 1
        or any(
            type(options[k]) is not int or options[k] < 0
            for k in ["design_seed", "bootstrap_seed"]
        )
    ):
        raise ValueError("niepoprawny projekt Sobola; N musi być potęgą dwóch")


def design(bounds, options):
    """Generuje projekt Saltellego bez indeksów drugiego rzędu.

    Args:
        bounds: Granice low/high parametrów i opcjonalna flaga log.
        options: Ustawienia projektu i progów diagnostycznych.

    Returns:
        Nazwy parametrów i macierz N * (D + 2) punktów jednostkowych.

    Raises:
        ValueError: Pusta przestrzeń Sobola.
    """
    _validate(options)
    if not bounds:
        raise ValueError("pusta przestrzeń Sobola")
    names = sorted(bounds)
    physical_values(names, np.zeros(len(names)), bounds)
    problem = {
        "num_vars": len(names),
        "names": names,
        "bounds": [[0.0, 1.0]] * len(names),
    }
    # Rozkład wejść jest iloczynem jednostajnych współrzędnych [0, 1].
    # Po transformacji log parametr nie ma rozkładu jednostajnego w skali fizycznej.
    x = sample(
        problem,
        options["base_samples"],
        calc_second_order=False,
        scramble=True,
        seed=options["design_seed"],
    )
    return names, x


def analyze_outputs(names, x, y, output_names, options):
    """Oblicza warunkowe indeksy Sobola z kompletnego projektu Saltellego.

    Args:
        names: Nazwy parametrów w kolejności kolumn projektu.
        x: Macierz punktów projektu w kolejności oceny.
        y: Macierz wyników projektu, wiersze odpowiadają x.
        output_names: Nazwy wyjść odpowiadające kolumnom wyników.
        options: Ustawienia projektu i progów diagnostycznych.

    Returns:
        Tabela S1, ST i ich niepewności; stałe wyjście ma status constant_output.

    Raises:
        ValueError: Niekompletny projekt Sobola; bez usuwania punktów/cech; niezgodny
            projekt Saltellego.
    """
    _validate(options)
    x, y = np.asarray(x, float), np.asarray(y, float)
    d, n = len(names), options["base_samples"]
    if (
        not d
        or len(set(names)) != d
        or len(set(output_names)) != len(output_names)
        or x.shape != (n * (d + 2), d)
        or y.shape != (len(x), len(output_names))
        or not np.isfinite(x).all()
        or not np.isfinite(y).all()
    ):
        raise ValueError("niekompletny projekt Sobola; bez usuwania punktów/cech")
    blocks = x.reshape(n, d + 2, d)
    for i in range(d):
        expected = blocks[:, 0].copy()
        expected[:, i] = blocks[:, -1, i]
        if not np.array_equal(blocks[:, i + 1], expected):
            raise ValueError("niezgodny projekt Saltellego")
    problem = {"num_vars": d, "names": names, "bounds": [[0.0, 1.0]] * d}
    rows = []
    for j, output in enumerate(output_names):
        # S1 i ST dzielą wkłady przez wariancję wyjścia; dla stałego wyjścia są nieokreślone.
        constant = np.std(y[:, j]) == 0
        values = (
            None
            if constant
            else analyze(
                problem,
                y[:, j],
                calc_second_order=False,
                num_resamples=options["bootstrap_resamples"],
                conf_level=options["confidence"],
                seed=options["bootstrap_seed"],
                print_to_console=False,
            )
        )
        for i, name in enumerate(names):
            row = {
                "parameter": name,
                "output": output,
                "status": "constant_output" if constant else "estimated",
            }
            row.update(
                {
                    key: None if constant else float(values[key][i])
                    for key in ["S1", "ST", "S1_conf", "ST_conf"]
                }
            )
            rows.append(row)
    return pd.DataFrame(rows)
