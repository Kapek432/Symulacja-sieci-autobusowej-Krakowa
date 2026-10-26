"""Filtr route_id przed S/objective i trwała pula równoległych replikacji."""

import json
import multiprocessing
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext, select_support
from krakbus.calib.objective import FrozenObjective, freeze_objective
from krakbus.calib.snapshot import verify_snapshot
from krakbus.calib.summary import summarize


def _initialize(context, partition):
    global _worker_api
    _worker_api = CalibrationAPI(context, workers=1, partition=partition)


def _evaluate(task):
    config, seed, route = task
    return _worker_api.context_for(route).evaluate(config, [seed])


@dataclass
class CalibrationAPI:
    """Interfejs kalibracji z buforem kontekstów linii i opcjonalną pulą procesów.

    Attributes:
        context: Wspólny kontekst migawki.
        frozen: Opcjonalny cel zamrożony na calib.
        workers: Liczba procesów do oceny replikacji.
        partition: Partycja calib albo valid; valid nie wyznacza skal celu.
    """

    context: CalibrationContext
    frozen: FrozenObjective | None = None
    workers: int = 1
    partition: str = "calib"
    _contexts: dict = field(default_factory=dict, init=False, repr=False)
    _objectives: dict = field(default_factory=dict, init=False, repr=False)
    _pool: object = field(default=None, init=False, repr=False)

    def __post_init__(self):
        """Sprawdza liczbę procesów i nazwę partycji danych.

        Raises:
            ValueError: Liczba procesów nie jest dodatnią liczbą całkowitą lub partycja
                jest nieznana.
        """
        if (
            type(self.workers) is not int
            or self.workers < 1
            or self.partition not in ("calib", "valid")
        ):
            raise ValueError("niepoprawna liczba replikacji/partition")

    @classmethod
    def from_snapshot(
        cls, path, routes=None, *, frozen=None, workers=1, partition="calib"
    ):
        """Tworzy API z utrwalonej migawki i opcjonalnego celu treningowego.

        Args:
            path: Katalog zweryfikowanej migawki danych.
            routes: Identyfikatory wybranych linii.
            frozen: Opcjonalna funkcja celu zamrożona na calib.
            workers: Liczba procesów roboczych.
            partition: Partycja migawki: calib albo valid.

        Returns:
            API dla żądanej partycji i liczby procesów roboczych.
        """
        meta = verify_snapshot(path)["metadata"]
        routes = meta["routes"] if routes is None else routes
        return cls(
            CalibrationContext.load(path, routes, partition=partition),
            frozen,
            workers,
            partition,
        )

    def context_for(self, route_id=None):
        """Zwraca wspólny kontekst lub buforowany kontekst pojedynczej linii.

        Args:
            route_id: Identyfikator linii; None wybiera cały kontekst.

        Returns:
            Kontekst z ograniczonym wsparciem i odpowiednimi sieciami.

        Raises:
            ValueError: Linia poza zakresem kontekstu; linia nieaktywna w GTFS.
        """
        if route_id is None:
            return self.context
        route = str(route_id)
        if route not in self.context.routes:
            raise ValueError("linia poza zakresem kontekstu")
        if route not in self._contexts:
            networks = {
                day: net
                for day, net in self.context.networks.items()
                if net.trips.route_id.astype(str).eq(route).any()
            }
            if not networks:
                raise ValueError("linia nieaktywna w GTFS")
            selected = pd.concat(
                [
                    net.trips.loc[net.trips.route_id.astype(str).eq(route)]
                    .reset_index()[["trip_id"]]
                    .assign(service_date=day)
                    for day, net in networks.items()
                ],
                ignore_index=True,
            )
            support = select_support(self.context.support, selected, [route])
            self._contexts[route] = replace(
                self.context,
                support=support,
                networks=networks,
                end_delays={day: self.context.end_delays[day] for day in networks},
                routes=[route],
            )
        return self._contexts[route]

    def summarize(self, events, *, route_id=None, source="sim"):
        """Oblicza statystyki zdarzeń na wsparciu wybranej linii lub całego kontekstu.

        Args:
            events: Tabela zdarzeń z datą, kursem, stop_sequence i opóźnieniami w
                sekundach.
            route_id: Identyfikator linii; None wybiera cały kontekst.
            source: Źródło zdarzeń: obs z filtrami jakości albo sim.

        Returns:
            Tabela statystyk zgodna ze wsparciem kontekstu.
        """
        return summarize(events, self.context_for(route_id).support, source=source)

    def objective(self, *, route_id=None, settings=None):
        """Udostępnia zamrożony cel lub wyznacza go wyłącznie na calib.

        Args:
            route_id: Identyfikator linii; None wybiera cały kontekst.
            settings: Ustawienia statystyk lub eksperymentu dla danego etapu.

        Returns:
            Zamrożony cel wspólny albo podzbiór cech pojedynczej linii.

        Raises:
            ValueError: Nie wolno wyznaczać objective na valid; wymagane ustawienia
                frozen objective; brak zamrożonych cech linii; zmienione ustawienia
                frozen objective.
        """
        route_id = None if route_id is None else str(route_id)
        context = self.context_for(route_id)
        if self.frozen is not None:
            if route_id is None:
                return self.frozen
            prefixes = tuple(
                f"{family}/{route_id}/" for family in ["segment", "loop", "chain"]
            )

            def select(frame):
                return (
                    frame.copy()
                    if frame.empty
                    else frame.loc[frame.index.str.startswith(prefixes)].copy()
                )

            features = select(self.frozen.features)
            if features.empty:
                raise ValueError("brak zamrożonych cech linii")
            excluded = (
                None if self.frozen.excluded is None else select(self.frozen.excluded)
            )
            return FrozenObjective(features, excluded)
        if self.partition != "calib":
            raise ValueError("nie wolno wyznaczać objective na valid")
        if settings is None:
            raise ValueError("wymagane ustawienia frozen objective")
        options = {
            "n_bootstrap": settings["bootstrap_replicates"],
            "seed": settings["bootstrap_seed"],
            "min_valid_fraction": settings["bootstrap_min_valid_fraction"],
            "scale_floors": settings["scale_floors"],
            "family_weights": settings["family_weights"],
        }
        signature = json.dumps(options, sort_keys=True)
        if route_id in self._objectives:
            old, objective = self._objectives[route_id]
            if signature != old:
                raise ValueError("zmienione ustawienia frozen objective")
            return objective
        objective = freeze_objective(context.support, **options)
        self._objectives[route_id] = signature, objective
        return objective

    def evaluate(self, config, seeds, *, route_id=None):
        """Ocenia replikacje sekwencyjnie lub przez pulę procesów.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            seeds: Różne nieujemne seedy replikacji symulacji.
            route_id: Identyfikator linii; None wybiera cały kontekst.

        Returns:
            Tabela średnich statystyk z zachowaniem wspólnego wsparcia replikacji.

        Raises:
            ValueError: Wymagane unikalne nieujemne seedy; niezgodne wsparcie
                replikacji.
        """
        if (
            not seeds
            or any(
                not isinstance(s, (int, np.integer)) or isinstance(s, bool) or s < 0
                for s in seeds
            )
            or len(set(seeds)) != len(seeds)
        ):
            raise ValueError("wymagane unikalne nieujemne seedy")
        context = self.context_for(route_id)
        if self.workers == 1:
            return context.evaluate(config, seeds)
        if self._pool is None:
            self._pool = ProcessPoolExecutor(
                max_workers=self.workers,
                mp_context=multiprocessing.get_context("spawn"),
                initializer=_initialize,
                initargs=(self.context, self.partition),
            )
        results = list(
            self._pool.map(_evaluate, [(config, int(s), route_id) for s in seeds])
        )
        first = results[0].copy()
        if any(
            not frame.drop(columns="value").equals(first.drop(columns="value"))
            for frame in results
        ):
            raise ValueError("niezgodne wsparcie replikacji")
        # map zachowuje kolejność seedów; np.mean nie pomija NaN.
        first["value"] = np.mean([r.value.to_numpy() for r in results], axis=0)
        return first

    def close(self):
        """Zamyka utworzoną pulę procesów i usuwa jej uchwyt."""
        if self._pool is not None:
            self._pool.shutdown(wait=True, cancel_futures=True)
            self._pool = None

    def __enter__(self):
        """Udostępnia API w bloku zarządzającym czasem życia puli procesów.

        Returns:
            Bieżąca instancja API.
        """
        return self

    def __exit__(self, *args):
        """Zamyka pulę procesów po opuszczeniu bloku kontekstu.

        Args:
            *args: Typ wyjątku, wyjątek i traceback przekazane przez protokół kontekstu.
        """
        self.close()
