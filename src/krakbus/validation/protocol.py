"""Jawny, niezmienny protokół porównania modeli."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Protocol:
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
        for name, days in self.cohorts:
            if day in days:
                return name
        raise ValueError(f"dzień poza kohortami: {day}")


def load_protocol(config: Path) -> Protocol:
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
