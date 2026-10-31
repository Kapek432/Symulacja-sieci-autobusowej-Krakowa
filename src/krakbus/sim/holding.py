"""Punkty kontroli i cele odstępów wyznaczane wyłącznie z rozkładu."""

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from krakbus.sim.network import Network


@dataclass(frozen=True)
class HoldPoint:
    """Jednoznaczny punkt kontroli linii i kierunku.

    Attributes:
        route_id: Tekstowy identyfikator linii.
        direction_id: Kierunek GTFS, bez łączenia przeciwnych kierunków.
        stop_id: Identyfikator słupka, nie całego zespołu przystankowego.
    """

    route_id: str
    direction_id: str
    stop_id: str

    def __post_init__(self):
        """Odrzuca puste lub nietekstowe identyfikatory punktu."""
        if any(
            not isinstance(x, str) or not x
            for x in (self.route_id, self.direction_id, self.stop_id)
        ):
            raise ValueError("niepoprawny punkt kontroli")


@dataclass(frozen=True)
class HoldingPolicy:
    """Ograniczenie holdingu i rozkładowe okno interwencji.

    Attributes:
        points: Unikalne punkty kontroli.
        max_hold_s: Maksymalny dodatkowy postój [s], zero oznacza kontrolę.
        start_s: Włączony początek okna odjazdów rozkładowych [s doby].
        end_s: Wyłączony koniec okna [s doby].
    """

    points: tuple[HoldPoint, ...]
    max_hold_s: float
    start_s: int = 18000
    end_s: int = 82800

    def __post_init__(self):
        """Sprawdza kompletność geometrii, skończony limit i okno."""
        if not self.points or len(set(self.points)) != len(self.points):
            raise ValueError("wymagane unikalne punkty kontroli")
        if (
            type(self.max_hold_s) not in (float, int)
            or not math.isfinite(self.max_hold_s)
            or self.max_hold_s < 0
        ):
            raise ValueError("niepoprawny limit holdingu")
        if (
            any(type(x) is not int for x in (self.start_s, self.end_s))
            or not 0 <= self.start_s < self.end_s
        ):
            raise ValueError("niepoprawne okno holdingu")


def prepare_holding(net: Network, policy: HoldingPolicy) -> pd.DataFrame:
    """Wyznacza H oraz jawne przyczyny pomijania wizyt punktów kontroli.

    Args:
        net: Pełny rozkład dnia z uporządkowaną sekwencją wierszy kursu.
        policy: Punkty, kierunki i okno; limit nie wpływa na geometrię.

    Returns:
        Wiersze wizyt z kluczem trip_id/stop_sequence, poprzednikiem rozkładowym,
        target_headway_s [s], eligible i reason. Wizyty poza oknem pozostają
        w tabeli, aby ich rzeczywiste odjazdy mogły aktualizować historię.

    Raises:
        ValueError: Punkt nie występuje lub jest odwiedzany wielokrotnie w kursie.
    """
    rows = net.stop_times.merge(
        net.trips[["route_id", "direction_id"]],
        left_on="trip_id",
        right_index=True,
        validate="many_to_one",
    )
    rows["route_id"] = rows.route_id.astype(str)
    rows["direction_id"] = rows.direction_id.astype(str)
    group = rows.groupby("trip_id", sort=False)
    rows["_terminal"] = group.cumcount().eq(0) | group.cumcount(ascending=False).eq(0)
    parts = []
    for point in policy.points:
        part = rows.loc[
            rows.route_id.eq(point.route_id)
            & rows.direction_id.eq(point.direction_id)
            & rows.stop_id.astype(str).eq(point.stop_id)
        ].copy()
        if part.empty:
            raise ValueError(f"brak punktu kontroli {point}")
        if part.trip_id.duplicated().any():
            raise ValueError("wielokrotne odwiedzenie punktu kontroli przez kurs")
        part = part.sort_values(["dep_s", "trip_id", "stop_sequence"])
        part["scheduled_departure_s"] = part.dep_s
        part["scheduled_prev_trip"] = part.trip_id.shift()
        part["target_headway_s"] = part.dep_s.diff()
        part["reason"] = "eligible"
        part.loc[part.target_headway_s.isna(), "reason"] = "no_scheduled_predecessor"
        part.loc[part.dep_s.duplicated(keep=False), "reason"] = "schedule_tie"
        part.loc[
            ~part.dep_s.between(policy.start_s, policy.end_s, inclusive="left"),
            "reason",
        ] = "outside_window"
        part.loc[part._terminal, "reason"] = "terminal"
        part["eligible"] = (
            part.reason.eq("eligible")
            & np.isfinite(part.target_headway_s)
            & part.target_headway_s.gt(0)
        )
        parts.append(part)
    cols = [
        "trip_id",
        "stop_sequence",
        "route_id",
        "direction_id",
        "stop_id",
        "scheduled_departure_s",
        "scheduled_prev_trip",
        "target_headway_s",
        "eligible",
        "reason",
    ]
    return (
        pd.concat(parts, ignore_index=True)[cols]
        .sort_values(["trip_id", "stop_sequence"])
        .reset_index(drop=True)
    )
