"""Wieloetykietowe planowe wyszukiwanie podróży z limitami marszu i przesiadek."""

import heapq
import itertools
import math
from bisect import bisect_left, bisect_right
from collections import defaultdict
from dataclasses import dataclass

from krakbus.journeys.models import Journey, Leg, Limits, Timetable, TransferRule, Trip
from krakbus.journeys.walking import WalkingNetwork


def _path_key(legs):
    return tuple(
        (v.kind, v.trip_id, v.route_id, v.from_node, v.to_node, v.start_s, v.end_s)
        for v in legs
    )


@dataclass(frozen=True)
class _Label:
    node: str
    time: float
    walk: float
    rides: int
    previous: Trip | None
    legs: tuple[Leg, ...]


def _dominates(a, b):
    if not (a.time <= b.time and a.walk <= b.walk and a.rides <= b.rides):
        return False
    # Przewagę czasu może zniwelować oczekiwanie na wspólny kurs. Przy tych
    # samych kosztach zachowujemy także późniejszą, lepszą ścieżkę remisu.
    return (
        a.walk < b.walk or a.rides < b.rides or _path_key(a.legs) <= _path_key(b.legs)
    )


def _specificity(rule: TransferRule):
    if rule.from_trip and rule.to_trip:
        return 6
    if (rule.from_trip and rule.to_route) or (rule.from_route and rule.to_trip):
        return 5
    if rule.from_trip or rule.to_trip:
        return 4
    if rule.from_route and rule.to_route:
        return 3
    return 2 if rule.from_route or rule.to_route else 1


class JourneyRouter:
    """Przygotowuje indeks rozkładu i pamięć dojść dla wielu wspólnych zapytań.

    Attributes:
        timetable: Rozkład o sprawdzonej chronologii i słupkach w grafie.
        walking: Graf jawnych dojść; nie tworzy krawędzi przestrzennych.
    """

    def __init__(self, timetable: Timetable, walking: WalkingNetwork):
        """Indeksuje dozwolone wsiadania bez zmiany źródłowego rozkładu.

        Args:
            timetable: Pełne kursy z flagami i regułami przesiadek.
            walking: Graf zawierający wszystkie słupki rozkładu jako węzły.

        Raises:
            ValueError: Niepełne pokrycie węzłów, duplikat realizacji lub błędny kurs.
        """
        if not set(timetable.stops) <= walking.nodes:
            raise ValueError("Graf dojść nie zawiera wszystkich słupków")
        self.timetable, self.walking = timetable, walking
        self._parents = {}
        for sid in timetable.stops:
            chain, node = [], sid
            while node:
                if node in chain or node not in timetable.stops:
                    raise ValueError("Błędna hierarchia przystanków")
                chain.append(node)
                node = timetable.stops[node].parent_station
            self._parents[sid] = tuple(chain)
        self._walk_cache = {}
        self._boarding_walk_cache = {}
        self._boarding = defaultdict(list)
        seen = set()
        for ti, trip in enumerate(timetable.trips):
            key = (trip.trip_id, trip.service_date)
            if key in seen or len(trip.stops) < 2:
                raise ValueError(
                    "Duplikat realizacji albo kurs bez pełnej listy słupków"
                )
            seen.add(key)
            previous = -math.inf
            for seq, visit in enumerate(trip.stops):
                if (
                    visit.stop_id not in timetable.stops
                    or not all(
                        math.isfinite(v) for v in [visit.arrival_s, visit.departure_s]
                    )
                    or visit.arrival_s < previous
                    or visit.departure_s < visit.arrival_s
                ):
                    raise ValueError("Błędna chronologia lub słupek kursu")
                previous = visit.departure_s
                if visit.pickup and seq < len(trip.stops) - 1:
                    self._boarding[visit.stop_id].append(
                        (visit.departure_s, trip.trip_id, trip.service_date, seq, ti)
                    )
        self._times = {}
        for node, visits in self._boarding.items():
            visits.sort()
            self._times[node] = [v[0] for v in visits]
        self._rules = defaultdict(list)
        for rule in timetable.transfer_rules:
            if (
                rule.from_stop not in timetable.stops
                or rule.to_stop not in timetable.stops
                or rule.kind not in [0, 1, 2, 3]
                or not math.isfinite(rule.minimum_s)
                or rule.minimum_s < 0
            ):
                raise ValueError("Niepoprawna reguła przesiadki")
            self._rules[(rule.from_stop, rule.to_stop)].append(rule)

    def _walks(self, node, limit):
        key = (node, limit)
        if key not in self._walk_cache:
            self._walk_cache[key] = self.walking.distances(node, limit)
        return self._walk_cache[key]

    def _boarding_walks(self, node, limit):
        key = (node, limit)
        if key not in self._boarding_walk_cache:
            # Sortowanie jest potrzebne dla stabilnych remisów. Chodniki po drodze
            # nie są miejscami wsiadania, więc nie kopiujemy ich do tego indeksu.
            self._boarding_walk_cache[key] = sorted(
                (stop, distance)
                for stop, distance in self._walks(node, limit).items()
                if stop in self._boarding
            )
        return self._boarding_walk_cache[key]

    def _rule(self, label, boarding_node, trip):
        matches = []
        candidates = [
            r
            for a in self._parents[label.node]
            for b in self._parents[boarding_node]
            for r in self._rules.get((a, b), ())
        ]
        for rule in candidates:
            if all(
                not expected or expected == actual
                for expected, actual in [
                    (rule.from_trip, label.previous.trip_id),
                    (rule.to_trip, trip.trip_id),
                    (rule.from_route, label.previous.route_id),
                    (rule.to_route, trip.route_id),
                ]
            ):
                matches.append(rule)
        if not matches:
            return None
        specificity = max(map(_specificity, matches))
        selected = [r for r in matches if _specificity(r) == specificity]
        if len(selected) != 1:
            raise ValueError("Niejednoznaczne reguły przesiadki o tej samej swoistości")
        return selected[0]

    def find(
        self, origin: str, destination: str, departure_s: float, limits: Limits
    ) -> Journey:
        """Znajduje najwcześniejsze dotarcie zgodne z limitami i regułami.

        Args:
            origin: Istniejący w grafie punkt początku, wspólny dla wariantów.
            destination: Istniejący punkt celu.
            departure_s: Początek podróży [sekundy epoki UTC], nie odjazd kursu.
            limits: Zweryfikowane limity marszu, przesiadek, buforów i horyzontu.

        Returns:
            Najwcześniejsze połączenie; remis rozstrzyga mniej przesiadek,
            krótszy marsz, następnie stabilny porządek ścieżki. Brak jest jawny.

        Raises:
            ValueError: Nieznany punkt, niefinitywny czas lub niejednoznaczna reguła.
        """
        if (
            origin not in self.walking.nodes
            or destination not in self.walking.nodes
            or not math.isfinite(departure_s)
        ):
            raise ValueError("Niepoprawne punkty lub czas zapytania")
        deadline = departure_s + limits.horizon_s
        queue, labels = [], defaultdict(list)
        serial = itertools.count()
        best = None
        speed = limits.walking_speed_m_s

        def bucket(label):
            # Przy regułach zależnych od poprzedniego kursu nie wolno scalać
            # stanów, których przyszłe dozwolone przesiadki mogą być różne.
            context = None
            if label.previous is not None and self._rules:
                context = (label.previous.trip_id, label.previous.route_id)
            return label.node, label.previous is None, context

        def put(label):
            if label.time > deadline or label.walk > limits.total_walk_m:
                return
            key = bucket(label)
            if any(_dominates(a, label) for a in labels[key]):
                return
            labels[key] = [a for a in labels[key] if not _dominates(label, a)]
            labels[key].append(label)
            heapq.heappush(queue, (label.time, next(serial), label))

        def journey_key(j):
            return j.arrival_s, j.transfers, j.walk_m, _path_key(j.legs)

        def consider_goal(label):
            nonlocal best
            goal_limit = (
                limits.total_walk_m if label.previous is None else limits.egress_limit_m
            )
            distance = self._walks(label.node, goal_limit).get(destination)
            if distance is None or label.walk + distance > limits.total_walk_m:
                return
            arrival = label.time + distance / speed
            if arrival > deadline or (best is not None and arrival > best.arrival_s):
                return
            tail = (
                (Leg("walk", label.node, destination, label.time, arrival, distance),)
                if distance
                else ()
            )
            candidate = Journey("found", departure_s, arrival, label.legs + tail)
            if best is None or journey_key(candidate) < journey_key(best):
                best = candidate

        initial = _Label(origin, departure_s, 0, 0, None, ())
        consider_goal(initial)
        put(initial)
        while queue:
            _, _, label = heapq.heappop(queue)
            if best is not None and label.time > best.arrival_s:
                break
            if label not in labels[bucket(label)]:
                continue
            walk_limit = (
                limits.access_limit_m
                if label.previous is None
                else limits.transfer_limit_m
            )
            buffer = (
                limits.initial_buffer_s
                if label.previous is None
                else limits.transfer_buffer_s
            )
            for node, distance in self._boarding_walks(label.node, walk_limit):
                if label.walk + distance > limits.total_walk_m:
                    continue
                walk_end = label.time + distance / speed
                ready = walk_end + buffer
                upper = min(deadline, best.arrival_s if best is not None else deadline)
                times = self._times[node]
                lo, hi = bisect_left(times, ready), bisect_right(times, upper)
                for depart, _, _, board_seq, ti in self._boarding[node][lo:hi]:
                    trip = self.timetable.trips[ti]
                    if label.previous is not None:
                        rule = self._rule(label, node, trip)
                        if rule is not None and (
                            rule.kind == 3 or depart < label.time + rule.minimum_s
                        ):
                            continue
                    walk_legs = (
                        (Leg("walk", label.node, node, label.time, walk_end, distance),)
                        if distance
                        else ()
                    )
                    wait_legs = (
                        (Leg("wait", node, node, walk_end, depart),)
                        if depart > walk_end
                        else ()
                    )
                    prefix = label.legs + walk_legs + wait_legs
                    for visit in trip.stops[board_seq + 1 :]:
                        if visit.arrival_s > upper or (
                            best is not None and visit.arrival_s > best.arrival_s
                        ):
                            break
                        if visit.dropoff:
                            ride = Leg(
                                "ride",
                                node,
                                visit.stop_id,
                                depart,
                                visit.arrival_s,
                                0,
                                trip.trip_id,
                                trip.route_id,
                            )
                            child = _Label(
                                visit.stop_id,
                                visit.arrival_s,
                                label.walk + distance,
                                label.rides + 1,
                                trip,
                                prefix + (ride,),
                            )
                            consider_goal(child)
                            if child.rides <= limits.max_transfers:
                                put(child)
        return best if best is not None else Journey("no_connection", departure_s, None)


def earliest_journey(
    timetable: Timetable,
    walking: WalkingNetwork,
    origin: str,
    destination: str,
    departure_s: float,
    limits: Limits,
) -> Journey:
    """Wyszukuje pojedynczą podróż; dla siatki należy ponownie używać JourneyRouter.

    Args:
        timetable: Pełny rozkład wariantu z przestrzeniami nazw.
        walking: Graf fizycznych dojść obejmujący słupki.
        origin: Węzeł początku.
        destination: Węzeł celu.
        departure_s: Początek dojścia [sekundy epoki UTC].
        limits: Zweryfikowane parametry modelu podróży.

    Returns:
        Połączenie z rozbiciem czasu albo jawny status no_connection.

    Raises:
        ValueError: Niepoprawny rozkład, graf, reguły lub zapytanie.
    """
    return JourneyRouter(timetable, walking).find(
        origin, destination, departure_s, limits
    )
