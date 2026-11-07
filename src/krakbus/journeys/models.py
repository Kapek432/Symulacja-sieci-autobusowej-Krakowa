"""Kontrakty wejść i wyników planowego wyszukiwania podróży."""

from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Stop:
    """Opisuje fizyczny słupek bez scalania po nazwie.

    Attributes:
        stop_id: Identyfikator z przestrzenią nazw zestawu.
        name: Nazwa prezentowana użytkownikowi.
        lat: Szerokość geograficzna w stopniach WGS84.
        lon: Długość geograficzna w stopniach WGS84.
        code: Kod słupka ze źródła, bez domniemania równoważności.
        parent_station: Identyfikator rodzica do dziedziczenia reguł, nie dojść.
    """

    stop_id: str
    name: str
    lat: float
    lon: float
    code: str = ""
    parent_station: str = ""


@dataclass(frozen=True)
class StopTime:
    """Zapisuje obsługę jednego słupka w kursie.

    Attributes:
        stop_id: Identyfikator słupka z przestrzenią nazw.
        arrival_s: Przyjazd jako sekundy epoki UTC.
        departure_s: Odjazd jako sekundy epoki UTC.
        pickup: Czy zwykłe wsiadanie jest dozwolone.
        dropoff: Czy zwykłe wysiadanie jest dozwolone.
    """

    stop_id: str
    arrival_s: float
    departure_s: float
    pickup: bool = True
    dropoff: bool = True


@dataclass(frozen=True)
class Trip:
    """Reprezentuje jedną realizację kursu w konkretnej dacie usług.

    Attributes:
        trip_id: Identyfikator źródłowego kursu z przestrzenią nazw.
        route_id: Linia z przestrzenią nazw.
        service_date: Data kalendarza GTFS, także dla godzin ponad 24:00.
        stops: Uporządkowane obsługi słupków, bez skracania kursu do okna zapytań.
    """

    trip_id: str
    route_id: str
    service_date: date
    stops: tuple[StopTime, ...]


@dataclass(frozen=True)
class TransferRule:
    """Ogranicza przesiadkę pomiędzy konkretnymi słupkami i kursami.

    Attributes:
        from_stop: Słupek wysiadania.
        to_stop: Słupek wsiadania.
        kind: Typ GTFS 0/1/2/3; 3 zakazuje przesiadki.
        minimum_s: Minimum od przyjazdu do następnego odjazdu [s].
        from_trip: Opcjonalny identyfikator poprzedniego kursu.
        to_trip: Opcjonalny identyfikator następnego kursu.
        from_route: Opcjonalna poprzednia linia.
        to_route: Opcjonalna następna linia.
    """

    from_stop: str
    to_stop: str
    kind: int = 0
    minimum_s: float = 0
    from_trip: str = ""
    to_trip: str = ""
    from_route: str = ""
    to_route: str = ""


@dataclass(frozen=True)
class Timetable:
    """Łączy jawne kursy, słupki, reguły i pochodzenie danych.

    Attributes:
        trips: Realizacje kursów, rozróżnione także przez service_date.
        stops: Słownik słupków według identyfikatorów z przestrzenią nazw.
        transfer_rules: Jawne ograniczenia przesiadek.
        sources: Metadane wersji i SHA wejść.
    """

    trips: tuple[Trip, ...]
    stops: dict[str, Stop]
    transfer_rules: tuple[TransferRule, ...] = ()
    sources: tuple[dict, ...] = ()


@dataclass(frozen=True)
class WalkLink:
    """Reprezentuje jawne, skierowane dojście po grafie.

    Attributes:
        from_node: Początek dojścia.
        to_node: Koniec dojścia, bez utożsamienia poziomów lub słupków.
        distance_m: Fizyczna długość dojścia w metrach.
    """

    from_node: str
    to_node: str
    distance_m: float


@dataclass(frozen=True)
class Limits:
    """Zawiera jawne parametry modelowe wyszukiwania jednej podróży.

    Attributes:
        walking_speed_m_s: Dodatnia prędkość marszu [m/s].
        access_limit_m: Maksymalna długość dojścia początkowego [m].
        egress_limit_m: Maksymalna długość dojścia końcowego [m].
        transfer_limit_m: Maksymalna długość pojedynczego dojścia przesiadkowego [m].
        total_walk_m: Maksymalny łączny marsz w podróży [m].
        max_transfers: Maksymalna liczba przesiadek, bez pierwszego wsiadania.
        initial_buffer_s: Bufor przed pierwszym odjazdem [s].
        transfer_buffer_s: Dodatkowy bufor przesiadki poza czasem marszu [s].
        horizon_s: Maksymalny czas podróży od początku dojścia [s].
    """

    walking_speed_m_s: float
    access_limit_m: float
    egress_limit_m: float
    transfer_limit_m: float
    total_walk_m: float
    max_transfers: int
    initial_buffer_s: float
    transfer_buffer_s: float
    horizon_s: float

    def __post_init__(self):
        """Odrzuca niepoprawne parametry zamiast korygować je po cichu."""
        import math

        if (
            not isinstance(self.max_transfers, int)
            or isinstance(self.max_transfers, bool)
            or self.max_transfers < 0
        ):
            raise ValueError("Niepoprawna liczba przesiadek")
        for key, value in vars(self).items():
            if (
                not isinstance(value, (int, float))
                or isinstance(value, bool)
                or not math.isfinite(value)
                or value < 0
            ):
                raise ValueError(f"Niepoprawny limit {key}")
        if self.walking_speed_m_s <= 0 or self.horizon_s <= 0:
            raise ValueError("Prędkość i horyzont muszą być dodatnie")


@dataclass(frozen=True)
class Leg:
    """Zapisuje jeden składnik czasu i ścieżki podróży.

    Attributes:
        kind: walk, wait albo ride; postoje wewnątrz kursu należą do ride.
        from_node: Początek składnika.
        to_node: Koniec składnika.
        start_s: Początek w sekundach epoki UTC.
        end_s: Koniec w sekundach epoki UTC.
        distance_m: Długość marszu [m], zero dla pozostałych składników.
        trip_id: Źródłowy kurs dla ride.
        route_id: Źródłowa linia dla ride.
    """

    kind: str
    from_node: str
    to_node: str
    start_s: float
    end_s: float
    distance_m: float = 0
    trip_id: str = ""
    route_id: str = ""


@dataclass(frozen=True)
class Journey:
    """Zapisuje połączenie lub jawny brak połączenia w ograniczeniach.

    Attributes:
        status: found albo no_connection, bez zastępczego czasu podróży.
        departure_s: Chwila rozpoczęcia dojścia [sekundy epoki UTC].
        arrival_s: Dotarcie do celu [sekundy epoki UTC], None dla braku połączenia.
        legs: Kolejne dojścia, oczekiwania i przejazdy.
    """

    status: str
    departure_s: float
    arrival_s: float | None
    legs: tuple[Leg, ...] = ()

    @property
    def total_s(self) -> float | None:
        """Zwraca całkowity czas [s] lub None dla braku połączenia."""
        return None if self.arrival_s is None else self.arrival_s - self.departure_s

    @property
    def walk_s(self) -> float:
        """Zwraca łączny czas marszu [s]."""
        return sum(v.end_s - v.start_s for v in self.legs if v.kind == "walk")

    @property
    def walk_m(self) -> float:
        """Zwraca łączną długość marszu [m]."""
        return sum(v.distance_m for v in self.legs if v.kind == "walk")

    @property
    def wait_s(self) -> float:
        """Zwraca czas oczekiwania wraz z buforami [s]."""
        return sum(v.end_s - v.start_s for v in self.legs if v.kind == "wait")

    @property
    def ride_s(self) -> float:
        """Zwraca czas w pojazdach, także postoje wewnątrz kursu [s]."""
        return sum(v.end_s - v.start_s for v in self.legs if v.kind == "ride")

    @property
    def transfers(self) -> int:
        """Zwraca liczbę przesiadek bez pierwszego wsiadania."""
        return max(0, sum(v.kind == "ride" for v in self.legs) - 1)
