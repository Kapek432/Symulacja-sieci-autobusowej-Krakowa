"""Konfiguracja projektu z `configs/config.yaml`."""

from dataclasses import dataclass
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG = ROOT / "configs" / "config.yaml"


@dataclass(frozen=True)
class DataConfig:
    """Ścieżki danych i strefa czasu używana w przetwarzaniu.

    Attributes:
        raw_dir: Katalog surowych zapisów loggera.
        processed_dir: Katalog pochodnych artefaktów.
        timezone: Nazwa strefy czasu dni obsługi.
    """

    raw_dir: Path
    processed_dir: Path
    timezone: str


@dataclass(frozen=True)
class EventsConfig:
    """Progi wykrywania i jakości zdarzeń w sekundach.

    Attributes:
        episode_gap_s: Maksymalna przerwa wewnątrz epizodu przystanku.
        unc_ok_s: Próg niepewności zdarzenia uznawanego za dobre.
        outlier_s: Próg oznaczania skrajnych opóźnień.
        wrong_day_min_s: Minimalna przewaga dopasowania alternatywnego dnia.
    """

    episode_gap_s: int
    unc_ok_s: int
    outlier_s: int
    wrong_day_min_s: int


@dataclass(frozen=True)
class ChainsConfig:
    """Ustawienia wiązania kursów na pętlach.

    Attributes:
        l_min_s: Minimalny dopuszczalny postój w sekundach.
    """

    l_min_s: int


@dataclass(frozen=True)
class DaysConfig:
    """Progi kompletności i podziału dni.

    Attributes:
        logger_gap_s: Próg przerwy loggera w sekundach.
        service_hours: Godziny okna oceny kompletności.
        max_gap_min: Maksymalna przerwa dopuszczalna dla kompletnego dnia, w minutach.
        min_events: Minimalna liczba zdarzeń dla kwalifikacji dnia.
        night_end_hour: Koniec nocnego okna w godzinach.
        special_days_file: Plik reguł dni specjalnych.
        split_file: Plik podziału calib/valid; None wyłącza nadawanie ról dni.
        valid_fraction: Udział walidacji w proponowanym podziale.
    """

    logger_gap_s: int
    service_hours: tuple[int, int]
    max_gap_min: float
    min_events: int
    night_end_hour: int
    special_days_file: Path
    split_file: Path | None
    valid_fraction: float


@dataclass(frozen=True)
class Config:
    """Zbiera niezmienne ustawienia pipeline danych.

    Attributes:
        data: Ścieżki i strefa czasu.
        events: Progi zdarzeń.
        chains: Reguły łączenia kursów.
        days: Kompletność i podział dni.
    """

    data: DataConfig
    events: EventsConfig
    chains: ChainsConfig
    days: DaysConfig


def _path(value: str, root: Path) -> Path:
    p = Path(value)
    return p if p.is_absolute() else root / p


def load_config(path: Path = DEFAULT_CONFIG, root: Path = ROOT) -> Config:
    """Wczytuje konfiguracje; sciezki wzgledne sa liczone od katalogu glownego projektu.

    Args:
        path: plik YAML z sekcjami `data`, `events`, `chains`, `days`.
        root: katalog, wzgledem ktorego rozwijane sa sciezki.

    Returns:
        Niezmienny obiekt konfiguracji.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    d, e, dy = raw["data"], raw["events"], raw["days"]
    return Config(
        data=DataConfig(
            raw_dir=_path(d["raw_dir"], root),
            processed_dir=_path(d["processed_dir"], root),
            timezone=d["timezone"],
        ),
        events=EventsConfig(
            episode_gap_s=int(e["episode_gap_s"]),
            unc_ok_s=int(e["unc_ok_s"]),
            outlier_s=int(e["outlier_s"]),
            wrong_day_min_s=int(e["wrong_day_min_s"]),
        ),
        chains=ChainsConfig(l_min_s=int(raw["chains"]["l_min_s"])),
        days=DaysConfig(
            logger_gap_s=int(dy["logger_gap_s"]),
            service_hours=(int(dy["service_hours"][0]), int(dy["service_hours"][1])),
            max_gap_min=float(dy["max_gap_min"]),
            min_events=int(dy["min_events"]),
            night_end_hour=int(dy["night_end_hour"]),
            special_days_file=_path(dy["special_days_file"], root),
            split_file=(
                _path(dy["split_file"], root) if dy["split_file"] is not None else None
            ),
            valid_fraction=float(dy["valid_fraction"]),
        ),
    )
