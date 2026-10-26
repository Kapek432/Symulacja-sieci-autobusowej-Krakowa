"""Grupy z metadanych GTFS i wspólne parametry lokalne, bez danych hold-out."""

from dataclasses import dataclass

import numpy as np
import pandas as pd

from krakbus.calib.fit import RouteSpace


def route_descriptors(networks):
    """Oblicza cechy linii wyłącznie z rozkładów GTFS.

    Args:
        networks: Mapowanie dat obsługi na sieci GTFS.

    Returns:
        Tabela median odstępów i czasów kursów w sekundach oraz liczebności.

    Raises:
        ValueError: Brak sieci GTFS; niepoprawny czas kursu GTFS.
    """
    frames = [
        net.trips.reset_index().assign(service_date=day)
        for day, net in networks.items()
    ]
    if not frames:
        raise ValueError("brak sieci GTFS")
    trips = pd.concat(frames, ignore_index=True)
    trips["route_id"] = trips.route_id.astype(str)
    trips = trips.sort_values(
        ["service_date", "route_id", "direction_id", "start_s", "trip_id"]
    )
    gap = trips.groupby(["service_date", "route_id", "direction_id"]).start_s.diff()
    trips["headway"] = gap.where(gap > 0)
    trips["duration"] = trips.end_s - trips.start_s
    if (
        not np.isfinite(trips.duration.to_numpy(float)).all()
        or trips.duration.lt(0).any()
    ):
        raise ValueError("niepoprawny czas kursu GTFS")
    return trips.groupby("route_id", sort=True).agg(
        median_headway_s=("headway", "median"),
        median_duration_s=("duration", "median"),
        n_trips=("trip_id", "size"),
        n_days=("service_date", "nunique"),
        n_headways=("headway", "count"),
    )


def group_plan(features, training_routes, excluded_routes):
    """Wyznacza grupy częstotliwości z progiem obliczonym tylko na treningu.

    Args:
        features: Tabela cech indeksowana nazwą, ze skalami i wagami z calib.
        training_routes: Linie dopuszczone do treningu.
        excluded_routes: Linie wyłączone z treningu.

    Returns:
        Próg w sekundach, przypisania grup i rozłączne role linii.

    Raises:
        ValueError: Pusty trening lub użycie linii walidacyjnej; brak jednoznacznych
            cech GTFS linii treningowych.
    """
    training = sorted(set(map(str, training_routes)))
    excluded = sorted(set(map(str, excluded_routes)))
    if not training or set(training) & set(excluded):
        raise ValueError("pusty trening lub użycie linii walidacyjnej")
    features = features.copy()
    features.index = features.index.astype(str)
    if features.index.has_duplicates or set(training) - set(features.index):
        raise ValueError("brak jednoznacznych cech GTFS linii treningowych")
    values = features.loc[training, "median_headway_s"].to_numpy(
        dtype=float, na_value=np.nan
    )
    finite = values[np.isfinite(values) & (values > 0)]
    # Próg pochodzi tylko z treningu; przypisanie wyłączonych linii używa ich metadanych GTFS.
    cutoff = float(np.median(finite)) if len(finite) else None
    assignments = {}
    for route, row in features.iterrows():
        gap = row.median_headway_s
        assignments[route] = (
            "pooled"
            if cutoff is None or pd.isna(gap) or gap <= 0
            else ("frequent" if gap <= cutoff else "regular")
        )
    if cutoff is None:
        members = {"pooled": training}
    else:
        members = {
            group: [route for route in training if assignments[route] == group]
            for group in ["frequent", "regular"]
        }
        members = {name: routes for name, routes in members.items() if routes}
    return {
        "cutoff_s": cutoff,
        "rule": "median positive GTFS interdeparture by route/direction; threshold median of training route descriptors only",
        "training_routes": training,
        "excluded_routes": excluded,
        "assignments": assignments,
        "members": members,
        "unclassified_training_routes": [
            r for r in training if assignments[r] == "pooled" and cutoff is not None
        ],
    }


@dataclass(frozen=True)
class GroupSpace:
    """Przestrzeń parametrów wspólnych dla członków poszczególnych grup.

    Attributes:
        members: Mapowanie grup na rozłączne, niepuste zbiory linii treningowych.
        excluded_routes: Linie niedopuszczone do dopasowania grup.
        stage: Identyfikator roboczego etapu pooling.
    """

    members: dict
    excluded_routes: tuple = ()
    stage = "group-pooling-provisional"

    def __post_init__(self):
        """Normalizuje członkostwo grup i sprawdza rozłączność ról linii.

        Raises:
            ValueError: Puste grupy, niedozwolone nazwy, duplikaty linii lub linie
                wyłączone.
        """
        members = {
            str(group): tuple(map(str, routes))
            for group, routes in self.members.items()
        }
        routes = [route for rs in members.values() for route in rs]
        if (
            not members
            or any(not rs for rs in members.values())
            or any("." in group for group in members)
            or len(set(routes)) != len(routes)
            or set(routes) & set(map(str, self.excluded_routes))
        ):
            raise ValueError("niepoprawne grupy, duplikat lub linia walidacyjna")
        object.__setattr__(self, "members", members)

    def values(self, config):
        """Odczytuje wartości parametrów aktywnych w tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.

        Returns:
            Słownik nazw i fizycznych wartości parametrów.
        """
        result = {}
        for group, routes in self.members.items():
            locals_ = [RouteSpace(route).values(config) for route in routes]
            result.update(
                {
                    # Mediana inicjuje wspólny parametr, a fit wiąże go dla całej grupy.
                    f"group.{group}.{name}": float(
                        np.median([v[name] for v in locals_])
                    )
                    for name in locals_[0]
                }
            )
        return result

    def apply(self, config, values):
        """Tworzy konfigurację z wartościami parametrów tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            values: Słownik skończonych parametrów group.<grupa>.<parametr>,
                z kluczami zgodnymi z self.values(config).

        Returns:
            Konfiguracja z zastosowanymi parametrami przestrzeni.

        Raises:
            ValueError: Niepełne lub nieskończone parametry grupowe.
        """
        if (
            set(values) != set(self.values(config))
            or not np.isfinite(list(values.values())).all()
        ):
            raise ValueError("niepełne lub nieskończone parametry grupowe")
        result = config
        for group, routes in self.members.items():
            local = {
                name: values[f"group.{group}.{name}"]
                for name in RouteSpace(routes[0]).values(config)
            }
            for route in routes:
                result = RouteSpace(route).apply(result, local)
        return result
