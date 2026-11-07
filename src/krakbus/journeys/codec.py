"""Jawny format pośredni rozkładów i grafu dla zamrożonych porównań."""

import json
from datetime import date
from pathlib import Path

from krakbus.journeys.models import (
    Stop,
    StopTime,
    Timetable,
    TransferRule,
    Trip,
    WalkLink,
)
from krakbus.journeys.walking import WalkingNetwork


def read_timetable(path: Path) -> tuple[Timetable, dict[str, list[str]]]:
    """Odczytuje znormalizowane kursy bez zmiany czasów i identyfikatorów.

    Args:
        path: JSON z trips, stops, transfer_rules i blocks. Stops jest słownikiem,
            daty usług mają ISO YYYY-MM-DD, a czasy jednostkę sekund epoki UTC.
            Blocks mapuje dodatkowe bloki na listy dodatkowych trip_id.

    Returns:
        Rozkład oraz przypisanie dodatkowych bloków do rachunku zajęcia.

    Raises:
        ValueError: Niepoprawna struktura albo niespójny identyfikator słupka.
    """
    try:
        data = json.loads(Path(path).read_text())
        stops = {k: Stop(**v) for k, v in data["stops"].items()}
        if any(k != v.stop_id for k, v in stops.items()):
            raise ValueError("Niespójne identyfikatory słupków")
        trips = tuple(
            Trip(
                v["trip_id"],
                v["route_id"],
                date.fromisoformat(v["service_date"]),
                tuple(StopTime(**s) for s in v["stops"]),
            )
            for v in data["trips"]
        )
        return Timetable(
            trips,
            stops,
            tuple(TransferRule(**v) for v in data.get("transfer_rules", [])),
            tuple(data.get("sources", [])),
        ), data.get("blocks", {})
    except (KeyError, TypeError) as error:
        raise ValueError("Niepoprawny format pośredni rozkładu") from error


def read_walking(path: Path, *, reject_trial: bool = False) -> WalkingNetwork:
    """Odczytuje graf z jawnymi węzłami i skierowanymi długościami w metrach.

    Args:
        path: JSON z nodes (lista identyfikatorów) i links (pola WalkLink).
        reject_trial: Odrzuca graf jawnie oznaczony jako niegotowy do routingu.

    Returns:
        Sprawdzony graf, bez domyślnych krawędzi między słupkami.

    Raises:
        ValueError: Niepoprawny format albo powtórzone węzły.
    """
    try:
        data = json.loads(Path(path).read_text())
        if reject_trial and data.get("routing_ready") is False:
            raise ValueError("Graf próbny wymaga audytu przed pełnym przebiegiem")
        if len(data["nodes"]) != len(set(data["nodes"])):
            raise ValueError("Powtórzony węzeł grafu")
        return WalkingNetwork(
            set(data["nodes"]), [WalkLink(**v) for v in data["links"]]
        )
    except (KeyError, TypeError) as error:
        raise ValueError("Niepoprawny format grafu dojść") from error
