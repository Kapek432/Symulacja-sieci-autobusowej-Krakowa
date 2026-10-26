"""Bank empiryczny wyłącznie z treningu i audyt obserwowanych poprzedników."""

import hashlib
from dataclasses import dataclass

import numpy as np
import pandas as pd


def _roles(training_routes, excluded_routes):
    training, excluded = set(map(str, training_routes)), set(map(str, excluded_routes))
    if not training or training & excluded:
        raise ValueError("pusty trening lub użycie linii walidacyjnej")
    return training, excluded


def _outside(net, routes):
    trips = net.trips
    selected = trips.loc[trips.route_id.astype(str).isin(set(map(str, routes)))]
    return selected.loc[
        selected.prev_trip.notna() & ~selected.prev_trip.isin(selected.index)
    ]


def audit_training_boundary(context, training_routes, excluded_routes):
    """Audytuje obserwowanych poprzedników kursów treningowych.

    Args:
        context: Kontekst z utrwalonym wsparciem, sieciami i warunkami brzegowymi.
        training_routes: Linie dopuszczone do treningu.
        excluded_routes: Linie wyłączone z treningu.

    Returns:
        Tabela poprzedników z opóźnieniem końcowym w sekundach i flagą obserwacji.

    Raises:
        ValueError: Obserwowany poprzednik linii walidacyjnej w treningu.
    """
    training, excluded = _roles(training_routes, excluded_routes)
    rows = []
    for day, net in context.networks.items():
        ends = context.end_delays[day]
        for trip, row in _outside(net, training).iterrows():
            prev_route = str(net.trips.loc[row.prev_trip, "route_id"])
            value = ends.get(row.prev_trip, np.nan)
            observed = bool(pd.notna(value) and np.isfinite(value))
            if observed and prev_route in excluded:
                raise ValueError("obserwowany poprzednik linii walidacyjnej w treningu")
            rows.append(
                {
                    "service_date": day,
                    "next_trip": trip,
                    "next_route": str(row.route_id),
                    "prev_trip": row.prev_trip,
                    "prev_route": prev_route,
                    "end_delay_s": value,
                    "observed": observed,
                }
            )
    return pd.DataFrame(
        rows,
        columns=[
            "service_date",
            "next_trip",
            "next_route",
            "prev_trip",
            "prev_route",
            "end_delay_s",
            "observed",
        ],
    )


@dataclass(frozen=True)
class EmpiricalBoundary:
    """Bank treningowych opóźnień końcowych dla prognoz wyłączonych linii.

    Attributes:
        table: Wiersze kursów treningowych z end_delay_s i grupą.
        assignments: Mapowanie linii na grupy.
        training_routes: Linie dostarczające obserwacji do banku.
        excluded_routes: Linie wyłączone z treningu banku.
    """

    table: pd.DataFrame
    assignments: dict
    training_routes: tuple
    excluded_routes: tuple

    @classmethod
    def from_context(cls, context, training_routes, excluded_routes, assignments):
        """Buduje bank skończonych opóźnień końcowych tylko z linii treningowych.

        Args:
            context: Kontekst z utrwalonym wsparciem, sieciami i warunkami brzegowymi.
            training_routes: Linie dopuszczone do treningu.
            excluded_routes: Linie wyłączone z treningu.
            assignments: Mapowanie identyfikatorów linii na nazwy grup.

        Returns:
            Bank empiryczny z grupami i utrwalonymi rolami linii.

        Raises:
            ValueError: Pusty bank empiryczny treningu.
        """
        training, excluded = _roles(training_routes, excluded_routes)
        frames = []
        for day, net in context.networks.items():
            selected = net.trips.loc[
                net.trips.route_id.astype(str).isin(training), ["route_id"]
            ].copy()
            selected["end_delay_s"] = context.end_delays[day].reindex(selected.index)
            selected = selected.loc[
                np.isfinite(selected.end_delay_s.to_numpy(dtype=float, na_value=np.nan))
            ]
            selected["route_id"] = selected.route_id.astype(str)
            selected["group"] = selected.route_id.map(assignments).fillna("pooled")
            frames.append(selected.reset_index().assign(service_date=day))
        table = (
            pd.concat(frames, ignore_index=True)
            .sort_values(["service_date", "trip_id"])
            .reset_index(drop=True)
        )
        if table.empty:
            raise ValueError("pusty bank empiryczny treningu")
        return cls(
            table, dict(assignments), tuple(sorted(training)), tuple(sorted(excluded))
        )

    def draw(self, net, routes, seed):
        """Losuje warunki brzegowe poprzedników z grupowego banku treningowego.

        Args:
            net: Dzienna sieć GTFS.
            routes: Identyfikatory wybranych linii.
            seed: Nieujemny seed generatora losowego.

        Returns:
            Seria opóźnień w sekundach indeksowana identyfikatorem poprzedniego kursu.

        Raises:
            ValueError: Niepoprawny seed banku.
        """
        if not isinstance(seed, (int, np.integer)) or seed < 0:
            raise ValueError("niepoprawny seed banku")
        result = {}
        for prev in sorted(set(_outside(net, routes).prev_trip)):
            group = self.assignments.get(str(net.trips.loc[prev, "route_id"]), "pooled")
            pool = self.table.loc[self.table.group.eq(group), "end_delay_s"].to_numpy(
                float
            )
            if not len(pool):
                pool = self.table.end_delay_s.to_numpy(float)
            # Osobny strumień poprzednika: zakres symulowanych linii nie zmienia losowania.
            key = int.from_bytes(
                hashlib.sha256(f"{net.service_date}|{prev}".encode()).digest()[:8],
                "little",
            )
            rng = np.random.default_rng(np.random.SeedSequence([int(seed), 8719, key]))
            result[prev] = float(rng.choice(pool))
        return pd.Series(result, dtype=float).sort_index()
