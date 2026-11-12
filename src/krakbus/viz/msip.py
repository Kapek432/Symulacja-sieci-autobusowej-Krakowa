"""Wybór rozłącznego frontu natywnych poziomów geometrii I3S."""

import math
from collections.abc import Callable, Iterable, Mapping, Sequence
from typing import Any


def obb_planar_radius(
    center: Sequence[float], half_size: Sequence[float], quaternion: Sequence[float]
) -> float:
    """Wyznacza poziomy promień obwiedni I3S, rzutując osie ECEF na lokalne ENU.

    Args:
        center: Długość i szerokość geograficzna w stopniach oraz wysokość środka.
        half_size: Trzy nieujemne półwymiary obwiedni w metrach.
        quaternion: Obrót osi obwiedni do ECEF w kolejności x, y, z, w.

    Returns:
        Połowa przekątnej prostokąta obejmującego rzut na wschód i północ, w metrach.
        Pionowe artefakty źródła nie wyznaczają poziomu detalu widoku z góry.

    Raises:
        ValueError: Złe rozmiary, nieskończone wartości lub zerowy kwaternion.
    """
    if len(center) != 3 or len(half_size) != 3 or len(quaternion) != 4:
        raise ValueError("Niepoprawny kształt obwiedni I3S")
    if not all(math.isfinite(v) for v in (*center, *half_size, *quaternion)) or any(
        v < 0 for v in half_size
    ):
        raise ValueError("Niepoprawne wartości obwiedni I3S")
    norm = math.sqrt(sum(v * v for v in quaternion))
    if norm == 0:
        raise ValueError("Zerowy kwaternion I3S")
    x, y, z, w = (v / norm for v in quaternion)
    axes = (
        (1 - 2 * (y * y + z * z), 2 * (x * y + z * w), 2 * (x * z - y * w)),
        (2 * (x * y - z * w), 1 - 2 * (x * x + z * z), 2 * (y * z + x * w)),
        (2 * (x * z + y * w), 2 * (y * z - x * w), 1 - 2 * (x * x + y * y)),
    )
    lon, lat = map(math.radians, center[:2])
    east = (-math.sin(lon), math.cos(lon), 0)
    north = (
        -math.sin(lat) * math.cos(lon),
        -math.sin(lat) * math.sin(lon),
        math.cos(lat),
    )
    extents = [
        sum(
            abs(sum(a * b for a, b in zip(direction, axis))) * size
            for axis, size in zip(axes, half_size)
        )
        for direction in (east, north)
    ]
    return math.hypot(*extents)


def ancestor_frontier(
    indices: Iterable[int],
    node: Callable[[int], Mapping[str, Any]],
    steps: int,
    *,
    root: int | None = None,
) -> set[int]:
    """Wybiera przodków z geometrią bez równoczesnego wyboru ich potomków.

    Args:
        indices: Indeksy węzłów przeznaczonych do pokrycia.
        node: Odczyt węzła I3S z kluczami index, opcjonalnie parentIndex i mesh.
        steps: Maksymalna liczba przejść do rodzica; zero zachowuje wejściowy poziom.
        root: Węzeł graniczny grupy; wybór nie przechodzi ponad niego.

    Returns:
        Indeksy rozłącznego frontu. Jeżeli dwa wybrane węzły są w relacji
        przodek-potomek, pozostaje przodek, który pokrywa również potomka.

    Raises:
        ValueError: Ujemna liczba przejść albo cykl w łańcuchu rodziców.
        KeyError: Czytnik nie zawiera wymaganego indeksu lub klucza index.
    """
    if steps < 0:
        raise ValueError("Liczba przejść nie może być ujemna")
    selected = set()
    for index in indices:
        current = node(index)
        seen = {current["index"]}
        for _ in range(steps):
            if current["index"] == root or "parentIndex" not in current:
                break
            parent = node(current["parentIndex"])
            if parent["index"] in seen:
                raise ValueError("Cykl rodziców I3S")
            seen.add(parent["index"])
            if "mesh" not in parent:
                break
            current = parent
        selected.add(current["index"])
    frontier = set()
    for index in selected:
        current = node(index)
        seen = {index}
        while current["index"] != root and "parentIndex" in current:
            current = node(current["parentIndex"])
            if current["index"] in seen:
                raise ValueError("Cykl rodziców I3S")
            seen.add(current["index"])
            if current["index"] in selected:
                break
        else:
            frontier.add(index)
    return frontier
