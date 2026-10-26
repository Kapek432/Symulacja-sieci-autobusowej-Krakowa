"""Jawny, niezmienny protokół porównania modeli."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Protocol:
    """Niezmienny kontrakt doboru dni, replikacji i metryk walidacji.

    Attributes:
        seeds: Unikalne nieujemne seedy replikacji symulacji.
        bootstrap_seed: Seed losowania całych dni w bootstrapie.
        bootstrap_resamples: Liczba prób bootstrap.
        confidence: Poziom ufności przedziałów w przedziale (0, 1).
        min_n: Minimalna liczebność wsparcia do oznaczenia metryki jako poprawnej.
        min_training_n: Minimalna liczebność lokalnej puli treningowej przed przejściem
            do poziomu ogólniejszego.
        window_s: Długość okna agregacji korelacji w sekundach.
        coverage_target: Docelowy udział zdarzeń calib obsługiwanych przez modele
            indywidualne.
        cohorts: Pary (nazwa kohorty, daty YYYY-MM-DD); daty kohort muszą być rozłączne.
        routes: Unikalne identyfikatory ocenianych linii.
        variants: Unikalne nazwy wariantów porównania.
        model_mode: Tryb: `temporal_route`, `spatial_loo` albo `post_route_fit`.
        calibration_days: Niepuste dni calib, rozłączne z dniami oceny.
        excluded_routes: Linie wyłączone z treningu w przestrzennym LOO.
        interaction_artifact: Ścieżka przypiętego artefaktu wariantu interakcji lub
            None.
        controls_per_pair: Maksymalna liczba kontroli dla pary połączonej blokiem.
        control_frequency_tolerance: Względna tolerancja częstotliwości przy doborze
            kontroli.
        block_min_windows: Minimalna liczba wspólnych okien do obliczenia korelacji
            pary.
        shared_pairs_limit: Limit diagnostycznych par linii na wspólnych odcinkach.
        workers: Liczba procesów roboczych.
        schema_version: Obsługiwana wersja schematu kontraktu.

    Raises:
        ValueError: Gdy seedy, progi, kohorty albo rozdział dni calib i oceny są
            niepoprawne.
    """

    seeds: tuple[int, ...]
    bootstrap_seed: int
    bootstrap_resamples: int
    confidence: float
    min_n: int
    min_training_n: int
    window_s: int
    coverage_target: float
    cohorts: tuple[tuple[str, tuple[str, ...]], ...]
    routes: tuple[str, ...]
    variants: tuple[str, ...]
    model_mode: str
    calibration_days: tuple[str, ...]
    excluded_routes: tuple[str, ...] = ("123", "138", "139", "194", "494", "704")
    interaction_artifact: str | None = None
    controls_per_pair: int = 5
    control_frequency_tolerance: float = 0.2
    block_min_windows: int = 5
    shared_pairs_limit: int = 10
    workers: int = 3
    schema_version: int = 1

    def __post_init__(self):
        """Sprawdza seedy, progi i rozłączność dni przed użyciem protokołu.

        Raises:
            ValueError: Gdy konfiguracja narusza kontrakt replikacji, kohort lub
                podziału calib/ocena.
        """
        if (
            not self.seeds
            or len(set(self.seeds)) != len(self.seeds)
            or any(type(s) is not int or s < 0 for s in self.seeds)
        ):
            raise ValueError("wymagane różne nieujemne seedy")
        if self.schema_version != 1 or self.model_mode not in (
            "temporal_route",
            "spatial_loo",
            "post_route_fit",
        ):
            raise ValueError("nieznany schemat/tryb modelu")
        if (
            not 0 < self.confidence < 1
            or not 0 < self.coverage_target <= 1
            or any(
                type(n) is not int or n < 1
                for n in (
                    self.bootstrap_resamples,
                    self.min_n,
                    self.min_training_n,
                    self.window_s,
                    self.workers,
                    self.controls_per_pair,
                    self.block_min_windows,
                    self.shared_pairs_limit,
                )
            )
            or type(self.bootstrap_seed) is not int
            or self.bootstrap_seed < 0
            or not 0 < self.control_frequency_tolerance < 1
        ):
            raise ValueError("niepoprawne progi protokołu")
        if not self.routes or len(set(self.routes)) != len(self.routes):
            raise ValueError("wymagane unikalne linie")
        if not self.variants or len(set(self.variants)) != len(self.variants):
            raise ValueError("wymagane unikalne warianty")
        seen = set()
        for name, days in self.cohorts:
            if name not in {"valid", "out_of_time", "weekend", "special"}:
                raise ValueError("nieznana kohorta")
            for day in days:
                date.fromisoformat(day)
                if day in seen:
                    raise ValueError("dzień w wielu kohortach")
                seen.add(day)
        if not self.calibration_days or set(self.calibration_days) & seen:
            raise ValueError("niepoprawne dni calib/valid protokołu")

    def cohort_for(self, day: str) -> str:
        """Odnajduje kohortę oceny przypisaną do daty obsługi.

        Args:
            day: Data obsługi w formacie YYYY-MM-DD.

        Returns:
            Nazwa kohorty obejmującej podany dzień.

        Raises:
            ValueError: Gdy dzień nie należy do żadnej kohorty protokołu.
        """
        for name, days in self.cohorts:
            if day in days:
                return name
        raise ValueError(f"dzień poza kohortami: {day}")


def load_protocol(config: Path) -> Protocol:
    """Wczytuje i waliduje niezmienny protokół z sekcji `validation` YAML.

    Args:
        config: Ścieżka konfiguracji YAML zawierającej protokół walidacji.

    Returns:
        Protokół z datami i identyfikatorami linii znormalizowanymi do tekstu.
    """
    raw = yaml.safe_load(config.read_text(encoding="utf-8"))["validation"]
    values = dict(raw)
    for name in ("seeds", "routes", "variants", "calibration_days"):
        values[name] = tuple(values[name])
    if "excluded_routes" in values:
        values["excluded_routes"] = tuple(map(str, values["excluded_routes"]))
    values["routes"] = tuple(map(str, values["routes"]))
    values["cohorts"] = tuple(
        (str(k), tuple(map(str, v))) for k, v in values["cohorts"].items()
    )
    return Protocol(**values)
