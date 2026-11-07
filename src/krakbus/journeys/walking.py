"""Dojścia po jawnych krawędziach bez łączenia słupków linią prostą."""

import heapq
import math
from collections import defaultdict
from pathlib import Path

import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.journeys.models import Limits, WalkLink


def load_limits(path: Path = DEFAULT_CONFIG) -> Limits:
    """Wczytuje parametry podróży z konfiguracji projektu.

    Args:
        path: YAML z sekcją journeys.limits, zawierającą wszystkie pola Limits.

    Returns:
        Sprawdzone limity w sekundach, metrach i metrach na sekundę.

    Raises:
        ValueError: Brak sekcji, nieznane pola albo niepoprawne parametry.
    """
    try:
        config = yaml.safe_load(Path(path).read_text())
        return Limits(**config["journeys"]["limits"])
    except (KeyError, TypeError) as error:
        raise ValueError("Brak poprawnej konfiguracji journeys.limits") from error


class WalkingNetwork:
    """Wyszukuje najkrótsze dojścia w skierowanym grafie fizycznych połączeń.

    Attributes:
        nodes: Niezmienny zbiór identyfikatorów wejść i słupków.
    """

    def __init__(self, nodes: set[str], links: list[WalkLink]):
        """Sprawdza i kopiuje węzły oraz jawne krawędzie.

        Args:
            nodes: Istniejące identyfikatory; brak węzła jest błędem danych.
            links: Skierowane dojścia ze skończoną nieujemną długością [m].

        Raises:
            ValueError: Pusty identyfikator, nieznany koniec albo błędna długość.
        """
        if any(not isinstance(n, str) or not n for n in nodes):
            raise ValueError("Niepoprawny identyfikator węzła dojścia")
        self.nodes = frozenset(nodes)
        self._edges = defaultdict(list)
        for edge in links:
            if (
                edge.from_node not in self.nodes
                or edge.to_node not in self.nodes
                or not math.isfinite(edge.distance_m)
                or edge.distance_m < 0
            ):
                raise ValueError("Niepoprawna krawędź dojścia")
            self._edges[edge.from_node].append((edge.to_node, edge.distance_m))

    def distances(self, origin: str, limit_m: float) -> dict[str, float]:
        """Zwraca minimalne odległości po grafie do osiągalnych węzłów.

        Args:
            origin: Istniejący węzeł początku.
            limit_m: Skończony, nieujemny limit długości dojścia [m], włącznie.

        Returns:
            Węzeł -> długość dojścia [m], wraz z origin o długości zero.
            Brak klucza oznacza brak dojścia w limicie, bez zastępczej geometrii.

        Raises:
            ValueError: Nieznany początek lub niepoprawny limit.
        """
        if origin not in self.nodes or not math.isfinite(limit_m) or limit_m < 0:
            raise ValueError("Niepoprawny początek lub limit dojścia")
        distances = {origin: 0.0}
        queue = [(0.0, origin)]
        while queue:
            distance, node = heapq.heappop(queue)
            if distance != distances[node]:
                continue
            for target, length in self._edges[node]:
                candidate = distance + length
                if candidate <= limit_m and candidate < distances.get(target, math.inf):
                    distances[target] = candidate
                    heapq.heappush(queue, (candidate, target))
        return distances
