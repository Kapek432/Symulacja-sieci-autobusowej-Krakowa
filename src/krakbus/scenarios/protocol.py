"""Walidowany, jawny protokół eksperymentu i wspólne seedy."""

import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import yaml

from krakbus.calib.split import identifier
from krakbus.config import ROOT
from krakbus.sim.holding import HoldingPolicy, HoldPoint


class UniqueLoader(yaml.SafeLoader):
    """Wczytuje bezpieczny YAML, odrzucając powtórzone klucze mapowań.

    Raises:
        ValueError: Ten sam klucz pojawia się w mapowaniu więcej niż raz.
    """

    def construct_mapping(self, node, deep=False):
        """Konstruuje mapowanie YAML z kontrolą unikalności kluczy.

        Args:
            node: Węzeł mapowania YAML; scalania są rozwijane przed kontrolą kluczy.
            deep: Czy obiekty zagnieżdżone mają być konstruowane głęboko.

        Returns:
            Słownik skonstruowanych kluczy i wartości.

        Raises:
            ValueError: Powtórzony klucz, również po rozwinięciu scalania.
        """
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in result:
                raise ValueError(f"powtórzony klucz YAML: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def read_yaml(path):
    """Wczytuje UTF-8 YAML z kontrolą powtórzonych kluczy.

    Args:
        path: Ścieżka pliku YAML.

    Returns:
        Obiekt zdeserializowany przez UniqueLoader.

    Raises:
        ValueError: Powtórzony klucz mapowania.
    """
    return yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)


def number(value, name, *, minimum=0, integer=False):
    """Sprawdza typ, skończoność i dolną granicę liczby protokołu.

    Args:
        value: Wartość do sprawdzenia; bool nie jest akceptowany jako liczba.
        name: Nazwa pola używana w komunikacie błędu.
        minimum: Dolna granica włącznie, w jednostce pola.
        integer: Czy wymagany jest dokładnie typ int zamiast int lub float.

    Returns:
        Wejściowa wartość bez konwersji.

    Raises:
        ValueError: Niepoprawny typ, nieskończona wartość lub naruszona dolna granica.
    """
    if (
        type(value) not in ((int,) if integer else (int, float))
        or not math.isfinite(value)
        or value < minimum
    ):
        raise ValueError(f"niepoprawne {name}")
    return value


@dataclass(frozen=True)
class MetricSettings:
    """Progi i okna obliczania miar scenariusza.

    Attributes:
        min_n: Minimalna liczba obserwacji dla miary, co najmniej 2.
        window_s: Długość okna wspólnych przyrostów w sekundach.
        analysis_start_s: Początek analizy w sekundach doby, włącznie.
        analysis_end_s: Koniec analizy w sekundach doby, wyłącznie.
        position_bins: Liczba przedziałów względnej pozycji na trasie.
        min_headway_s: Dolny próg rozkładowego odstępu w sekundach.
        max_headway_s: Górny próg rozkładowego odstępu w sekundach.

    Raises:
        ValueError: Niepoprawny typ, niedodatni próg lub nieuporządkowane granice.
    """

    min_n: int = 10
    window_s: int = 7200
    analysis_start_s: int = 18000
    analysis_end_s: int = 82800
    position_bins: int = 10
    min_headway_s: int = 180
    max_headway_s: int = 3600

    def __post_init__(self):
        """Sprawdza liczebności, przedziały czasu i granice odstępów.

        Raises:
            ValueError: Niepoprawny typ, dolna granica lub kolejność granic analizy i
                odstępów.
        """
        for key in (
            "min_n",
            "window_s",
            "position_bins",
            "min_headway_s",
            "max_headway_s",
        ):
            number(
                getattr(self, key),
                key,
                minimum=2 if key == "min_n" else 1,
                integer=True,
            )
        number(self.analysis_start_s, "analysis_start_s", integer=True)
        number(self.analysis_end_s, "analysis_end_s", integer=True)
        if (
            self.analysis_end_s <= self.analysis_start_s
            or self.max_headway_s <= self.min_headway_s
        ):
            raise ValueError("niepoprawne okno analizy/odstępów")


@dataclass(frozen=True)
class SegmentShock:
    """Specyfikacja dodatkowego wspólnego opóźnienia jednego odcinka.

    Attributes:
        from_stop: Identyfikator przystanku początku odcinka.
        to_stop: Identyfikator innego przystanku końca odcinka.
        start_s: Początek okna rozkładowych odjazdów w sekundach doby, włącznie.
        end_s: Koniec okna w sekundach doby, wyłącznie.
        delay_s: Nieujemny skok u w sekundach na odcinek.

    Raises:
        ValueError: Pusty lub zapętlony odcinek, niepoprawny czas/skok lub puste okno.
    """

    from_stop: str
    to_stop: str
    start_s: int
    end_s: int
    delay_s: float

    def __post_init__(self):
        """Sprawdza końce odcinka, przedział czasu i wielkość skoku.

        Raises:
            ValueError: Pusty lub zapętlony odcinek, niepoprawna liczba albo puste okno.
        """
        if not self.from_stop or not self.to_stop or self.from_stop == self.to_stop:
            raise ValueError("niepoprawny odcinek zakłócenia")
        number(self.start_s, "start_s", integer=True)
        number(self.end_s, "end_s", integer=True)
        number(self.delay_s, "delay_s")
        if self.end_s <= self.start_s:
            raise ValueError("puste okno zakłócenia")


@dataclass(frozen=True)
class ImpactSettings:
    """Ustawienia pomiaru zasięgu i potwierdzenia powrotu po zakłóceniu.

    Attributes:
        threshold_s: Dodatni próg maksimum przyrostu opóźnienia kursu w sekundach.
        bin_s: Szerokość okna profilu wygasania w sekundach.
        recovery_threshold_s: Nieujemny próg średniego przyrostu oznaczający powrót [s].
        recovery_bins: Wymagana liczba kolejnych okien spełniających próg.

    Raises:
        ValueError: Niedozwolony typ, nieskończona wartość lub naruszona dolna granica.
    """

    threshold_s: float = 30
    bin_s: int = 900
    recovery_threshold_s: float = 10
    recovery_bins: int = 3

    def __post_init__(self):
        """Sprawdza progi zasięgu oraz szerokość i liczbę okien powrotu.

        Raises:
            ValueError: Niepoprawny typ, nieskończona wartość lub naruszona dolna
                granica.
        """
        number(self.threshold_s, "threshold_s", minimum=0.000001)
        number(self.bin_s, "bin_s", minimum=1, integer=True)
        number(self.recovery_threshold_s, "recovery_threshold_s")
        number(self.recovery_bins, "recovery_bins", minimum=1, integer=True)


@dataclass(frozen=True)
class FrequencyChange:
    """Ustawienia deterministycznej zmiany częstotliwości kursów.

    Attributes:
        routes: Unikalne identyfikatory linii objętych interwencją.
        mode: control, thin albo insert.
        every: Co którą kwalifikowaną pozycję lub przerwę wybierać, co najmniej 2.
        start_s: Początek okna startów kursów w sekundach doby, włącznie.
        end_s: Koniec okna startów kursów w sekundach doby, włącznie.
        min_turnaround_s: Minimalny czas obrotu na zgodnym terminalu w sekundach.

    Raises:
        ValueError: Niepoprawne linie, tryb, liczby lub puste okno.
    """

    routes: tuple[str, ...]
    mode: str
    every: int = 4
    start_s: int = 18000
    end_s: int = 82800
    min_turnaround_s: int = 360

    def __post_init__(self):
        """Sprawdza linie, tryb, częstość wyboru i okno interwencji.

        Raises:
            ValueError: Niepoprawne identyfikatory, powtórzone linie, nieznany tryb lub
                błędne liczby.
        """
        if not self.routes or len(set(self.routes)) != len(self.routes):
            raise ValueError("wymagane unikalne linie interwencji")
        for route in self.routes:
            identifier(route)
        if self.mode not in {"control", "thin", "insert"}:
            raise ValueError("nieobsługiwany tryb częstotliwości")
        number(self.every, "every", minimum=2, integer=True)
        for key in ("start_s", "end_s", "min_turnaround_s"):
            number(getattr(self, key), key, integer=True)
        if self.end_s <= self.start_s:
            raise ValueError("puste okno częstotliwości")


@dataclass(frozen=True)
class FrozenModelSource:
    """Jawne, zamrożone źródła oceny i parametrów niezależne od rejestru M4.

    Attributes:
        evaluation_snapshot: Migawka sieci dni oceny z kopią manifestu calib.
        model_path: Samowystarczalny YAML parametrów symulacji.
        label: Nazwa kontekstu, np. reference lub candidate; nie ocena jego jakości.
        training_sha: Oczekiwany SHA-256 manifestu calib.
        evaluation_sha: Oczekiwany SHA-256 manifestu oceny.
        model_sha: Oczekiwany SHA-256 pliku parametrów.
    """

    evaluation_snapshot: Path
    model_path: Path
    label: str
    training_sha: str
    evaluation_sha: str
    model_sha: str

    def __post_init__(self):
        """Odrzuca niepełne tożsamości źródeł i niepoprawną nazwę kontekstu."""
        identifier(self.label)
        for value in (self.training_sha, self.evaluation_sha, self.model_sha):
            if (
                not isinstance(value, str)
                or len(value) != 64
                or any(c not in "0123456789abcdef" for c in value)
            ):
                raise ValueError("wymagany SHA-256 źródła")


@dataclass(frozen=True)
class PrioritySegment:
    """Skierowany odcinek selektywnego priorytetu linii.

    Attributes:
        route_id: Linia uprawniona do priorytetu.
        direction_id: Kierunek GTFS.
        from_stop: Słupek odjazdu na odcinek.
        to_stop: Słupek następnego przyjazdu.
    """

    route_id: str
    direction_id: str
    from_stop: str
    to_stop: str

    def __post_init__(self):
        """Odrzuca niepełne identyfikatory i odcinek do tego samego słupka."""
        if (
            any(
                not isinstance(x, str) or not x
                for x in (
                    self.route_id,
                    self.direction_id,
                    self.from_stop,
                    self.to_stop,
                )
            )
            or self.from_stop == self.to_stop
        ):
            raise ValueError("niepoprawny odcinek priorytetu")


@dataclass(frozen=True)
class PriorityPolicy:
    """Warunkowa zmiana skali eta przy zachowanym polu u i dryfie.

    Attributes:
        segments: Unikalne skierowane odcinki i uprawnione linie/kierunki.
        eta_factor: Mnożnik skali eta z [0,1], nie mnożnik wariancji.
        start_s: Włączony początek okna odjazdów rozkładowych [s doby].
        end_s: Wyłączony koniec tego okna [s doby].
    """

    segments: tuple[PrioritySegment, ...]
    eta_factor: float
    start_s: int = 18000
    end_s: int = 82800

    def __post_init__(self):
        """Sprawdza geometrię, skończony mnożnik i uporządkowane okno."""
        if not self.segments or len(set(self.segments)) != len(self.segments):
            raise ValueError("wymagane unikalne odcinki priorytetu")
        number(self.eta_factor, "eta_factor")
        if self.eta_factor > 1:
            raise ValueError("eta_factor musi należeć do [0,1]")
        number(self.start_s, "start_s", integer=True)
        number(self.end_s, "end_s", integer=True)
        if self.end_s <= self.start_s:
            raise ValueError("niepoprawne okno priorytetu")


@dataclass(frozen=True)
class Variant:
    """Definiuje pojedynczy wariant interwencji względem modelu bazowego.

    Attributes:
        name: Unikalna w protokole nazwa; baseline oznacza brak interwencji.
        layover_factor: Nieujemny mnożnik efektywnego zapasu reguły pętli.
        overrides: Ścieżka parametru -> wartość w jednostce parametru.
        shocks: Lokalne skoki wspólnego pola u.
        frequency: Opcjonalna zmiana częstotliwości wykluczająca pozostałe interwencje.
        holding: Opcjonalne punkty kontroli i limit dodatkowego postoju [s].
        priority: Opcjonalna maska odcinków i mnożnik podpisanego szumu eta.

    Raises:
        ValueError: Niepoprawna nazwa, parametr, połączenie interwencji lub zmieniony
            baseline.
    """

    name: str
    layover_factor: float = 1.0
    overrides: dict[str, float] = field(default_factory=dict)
    shocks: tuple[SegmentShock, ...] = ()
    frequency: FrequencyChange | None = None
    holding: HoldingPolicy | None = None
    priority: PriorityPolicy | None = None

    def __post_init__(self):
        """Sprawdza nazwę, nadpisania i zgodność rodzajów interwencji.

        Raises:
            ValueError: Niedozwolone parametry, zmieniony baseline albo wykluczające się
                interwencje.
        """
        identifier(self.name)
        number(self.layover_factor, "layover_factor")
        for key, value in self.overrides.items():
            allowed = {
                "eta.scale_s",
                "loop.l_min_s",
                "loop.delta_mean_s",
                "loop.delta_sd_s",
                "day_effect_sd_s",
                "u.sigma_s",
                "u.rho",
                "gamma",
            }
            if key not in allowed and not key.startswith("drift_s_per_min."):
                raise ValueError(f"nieobsługiwany override {key}")
            minimum = (
                -float("inf")
                if key == "loop.delta_mean_s" or key.startswith("drift_s_per_min.")
                else 0
            )
            number(value, key, minimum=minimum)
            if key == "u.rho" and value >= 1:
                raise ValueError("rho musi być <1")
        if self.frequency and (
            self.shocks or self.overrides or self.layover_factor != 1
        ):
            raise ValueError("S3 bez równoczesnych innych interwencji")
        if self.name == "baseline" and (
            self.layover_factor != 1
            or self.overrides
            or self.shocks
            or self.frequency
            or self.holding
            or self.priority
        ):
            raise ValueError("baseline bez interwencji")


@dataclass(frozen=True)
class ScenarioProtocol:
    """Walidowany opis sparowanego eksperymentu na zamrożonym modelu.

    Attributes:
        name: Nazwa eksperymentu.
        snapshot: Ścieżka zamrożonych danych kalibracji.
        registry: Rejestr modeli linii lub None dla jawnego pliku modelu.
        model_mode: temporal_route, post_route_fit albo frozen_file.
        routes: Unikalne linie zakresu.
        days: Unikalne daty obsługi ISO.
        engine: fast, simpy albo operational; fast wymaga gamma=0 w nadpisaniach.
        base_seed: Ziarno nadrzędne replikacji.
        replications: Liczba par realizacji, co najmniej 30 poza smoke.
        variants: Unikalne warianty obejmujące dokładnie jeden baseline.
        smoke: Czy dopuścić krótki przebieg techniczny.
        bootstrap_seed: Ziarno bootstrapu całych replikacji.
        bootstrap_resamples: Liczba próbek bootstrapu, co najmniej 100.
        confidence: Poziom przedziału Monte Carlo z zakresu (0, 1).
        metrics: Okna i progi miar.
        impact: Progi zasięgu i powrotu po zakłóceniu.
        references: Nazwy wariantów odniesienia efektów.
        frozen_model: Jawne źródła calib/oceny i modelu zamiast rejestru M4.

    Raises:
        ValueError: Niepoprawne pola, niezgodne interwencje, referencje lub horyzont
            obserwacji.
    """

    name: str
    snapshot: Path
    registry: Path | None
    model_mode: str
    routes: tuple[str, ...]
    days: tuple[str, ...]
    engine: str
    base_seed: int
    replications: int
    variants: tuple[Variant, ...]
    smoke: bool = False
    bootstrap_seed: int = 1421
    bootstrap_resamples: int = 1000
    confidence: float = 0.95
    metrics: MetricSettings = field(default_factory=MetricSettings)
    impact: ImpactSettings = field(default_factory=ImpactSettings)
    references: tuple[str, ...] = ("baseline",)
    frozen_model: FrozenModelSource | None = None

    def __post_init__(self):
        """Sprawdza spójność całego protokołu sparowanego eksperymentu.

        Raises:
            ValueError: Niepoprawne pola, referencje, warianty, geometria lub horyzont
                obserwacji.
        """
        identifier(self.name)
        if type(self.smoke) is not bool:
            raise ValueError("smoke musi być bool")
        number(
            self.replications,
            "replications",
            minimum=1 if self.smoke else 30,
            integer=True,
        )
        number(self.base_seed, "seed", integer=True)
        number(self.bootstrap_seed, "bootstrap_seed", integer=True)
        number(
            self.bootstrap_resamples, "bootstrap_resamples", minimum=100, integer=True
        )
        number(self.confidence, "confidence")
        if not 0 < self.confidence < 1:
            raise ValueError("confidence poza (0,1)")
        if self.model_mode not in {
            "temporal_route",
            "post_route_fit",
            "frozen_file",
        } or self.engine not in {"fast", "simpy", "operational"}:
            raise ValueError("nieobsługiwany model/silnik")
        if self.frozen_model is not None:
            if (
                self.registry is not None
                or self.model_mode != "frozen_file"
                or self.engine != "operational"
            ):
                raise ValueError("zamrożony plik wymaga operational bez rejestru")
            if any(
                v.frequency or v.shocks or v.overrides or v.layover_factor != 1
                for v in self.variants
            ):
                raise ValueError("S4/S5 bez interwencji legacy")
        elif (
            self.model_mode == "frozen_file"
            or self.engine == "operational"
            or self.registry is None
        ):
            raise ValueError("wymagane jawne źródła zamrożonego modelu")
        has_holding = any(v.holding for v in self.variants)
        has_priority = any(v.priority for v in self.variants)
        if has_holding and has_priority:
            raise ValueError("S4 i S5 wymagają osobnych eksperymentów")
        for attr, geometry in [("holding", "points"), ("priority", "segments")]:
            policies = [getattr(v, attr) for v in self.variants if getattr(v, attr)]
            if policies:
                if (
                    len({(getattr(p, geometry), p.start_s, p.end_s) for p in policies})
                    != 1
                ):
                    raise ValueError("wymagana wspólna geometria i okno operacyjne")
                if any(
                    x.route_id not in self.routes
                    for p in policies
                    for x in getattr(p, geometry)
                ):
                    raise ValueError("interwencja poza zakresem linii")
        if (has_holding or has_priority) and self.frozen_model is None:
            raise ValueError("holding wymaga jawnego modelu operacyjnego")
        for items in (self.routes, self.days):
            if not items or len(items) != len(set(items)):
                raise ValueError("wymagane unikalne linie/dni")
        for day in self.days:
            date.fromisoformat(day)
        for route in self.routes:
            identifier(route)
        names = [v.name for v in self.variants]
        if not names or len(names) != len(set(names)) or "baseline" not in names:
            raise ValueError("wymagany jeden baseline i unikalne warianty")
        if (
            not self.references
            or len(set(self.references)) != len(self.references)
            or not set(self.references) <= set(names)
        ):
            raise ValueError("niepoprawne referencje wariantów")
        changes = [v.frequency for v in self.variants if v.frequency]
        if changes:
            geometry = {
                (c.routes, c.every, c.start_s, c.end_s, c.min_turnaround_s)
                for c in changes
            }
            if len(geometry) != 1 or not set(changes[0].routes) <= set(self.routes):
                raise ValueError("S3 wymaga wspólnej interwencji w zakresie")
            if any(
                v.shocks or v.overrides or v.layover_factor != 1 for v in self.variants
            ):
                raise ValueError("S3 bez równoczesnych innych interwencji")
        if self.engine == "fast" and any(
            v.overrides.get("gamma", 0) != 0 for v in self.variants
        ):
            raise ValueError("fast wymaga gamma=0")

        geometries = {
            tuple(
                sorted((s.from_stop, s.to_stop, s.start_s, s.end_s) for s in v.shocks)
            )
            for v in self.variants
            if v.shocks
        }
        if len(geometries) > 1:
            raise ValueError("S2 wymaga wspólnej geometrii i okna wariantów")
        if geometries:
            if any(v.overrides or v.layover_factor != 1 for v in self.variants):
                raise ValueError("S2 bez równoczesnych innych interwencji")
            if any(
                s.end_s >= self.metrics.analysis_end_s
                for v in self.variants
                for s in v.shocks
            ):
                raise ValueError("brak horyzontu obserwacji po zakłóceniu")


def replication_seeds(base_seed: int, n: int) -> tuple[int, ...]:
    """Wyprowadza powtarzalne seedy niezależnych strumieni replikacji.

    Args:
        base_seed: Nieujemne całkowite ziarno nadrzędne SeedSequence.
        n: Dodatnia liczba strumieni.

    Returns:
        Krotka n ziaren uint64 zamienionych na liczby int.

    Raises:
        ValueError: Ziarno lub liczba strumieni nie spełnia wymagań liczbowych.
    """
    number(base_seed, "base_seed", integer=True)
    number(n, "n", minimum=1, integer=True)
    return tuple(
        int(s.generate_state(1, dtype=np.uint64)[0])
        for s in np.random.SeedSequence(base_seed).spawn(n)
    )


def load_protocol(path: Path, config: Path) -> ScenarioProtocol:
    """Łączy YAML scenariusza z domyślnymi ustawieniami konfiguracji.

    Sekcje metrics i impact są scalane po polach. Ścieżki względne snapshotu
    oraz rejestru są rozwiązywane względem katalogu projektu.

    Args:
        path: Ścieżka pliku protokołu scenariusza.
        config: Ścieżka konfiguracji z opcjonalną sekcją scenarios.

    Returns:
        Zwalidowany ScenarioProtocol z obiektami wariantów i ustawień.

    Raises:
        ValueError: Powtórzone klucze YAML lub niepoprawne pola protokołu.
    """
    raw = read_yaml(path)
    defaults = read_yaml(config).get("scenarios", {})
    values = defaults | raw
    values["metrics"] = MetricSettings(
        **(defaults.get("metrics", {}) | raw.get("metrics", {}))
    )
    values["impact"] = ImpactSettings(
        **(defaults.get("impact", {}) | raw.get("impact", {}))
    )
    values["variants"] = tuple(
        Variant(
            **(
                v
                | {
                    "priority": PriorityPolicy(
                        **(
                            v["priority"]
                            | {
                                "segments": tuple(
                                    PrioritySegment(
                                        **{k: str(x) for k, x in seg.items()}
                                    )
                                    for seg in v["priority"]["segments"]
                                )
                            }
                        )
                    )
                    if v.get("priority")
                    else None,
                    "holding": HoldingPolicy(
                        **(
                            v["holding"]
                            | {
                                "points": tuple(
                                    HoldPoint(**{k: str(x) for k, x in point.items()})
                                    for point in v["holding"]["points"]
                                )
                            }
                        )
                    )
                    if v.get("holding")
                    else None,
                    "frequency": FrequencyChange(
                        **(
                            v["frequency"]
                            | {"routes": tuple(map(str, v["frequency"]["routes"]))}
                        )
                    )
                    if v.get("frequency")
                    else None,
                    "shocks": tuple(
                        SegmentShock(
                            **(
                                s
                                | {
                                    "from_stop": str(s["from_stop"]),
                                    "to_stop": str(s["to_stop"]),
                                }
                            )
                        )
                        for s in v.get("shocks", [])
                    ),
                }
            )
        )
        for v in values["variants"]
    )
    values["references"] = tuple(values.get("references", ("baseline",)))
    values["routes"] = tuple(map(str, values["routes"]))
    values["days"] = tuple(map(str, values["days"]))
    if values.get("frozen_model"):
        source = dict(values["frozen_model"])
        for key in ("evaluation_snapshot", "model_path"):
            path = Path(source[key])
            source[key] = path if path.is_absolute() else ROOT / path
        values["frozen_model"] = FrozenModelSource(**source)
        values.setdefault("registry", None)
    for key in ("snapshot", "registry"):
        if values.get(key) is not None:
            p = Path(values[key])
            values[key] = p if p.is_absolute() else ROOT / p
    return ScenarioProtocol(**values)
