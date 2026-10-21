"""Walidowany, jawny protokół eksperymentu i wspólne seedy."""

import math
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import yaml

from krakbus.calib.split import identifier
from krakbus.config import ROOT


class UniqueLoader(yaml.SafeLoader):
    """Powtórzone klucze nie mogą po cichu zmieniać interwencji."""

    def construct_mapping(self, node, deep=False):
        self.flatten_mapping(node)
        result = {}
        for key_node, value_node in node.value:
            key = self.construct_object(key_node, deep=deep)
            if key in result:
                raise ValueError(f"powtórzony klucz YAML: {key}")
            result[key] = self.construct_object(value_node, deep=deep)
        return result


def read_yaml(path):
    return yaml.load(path.read_text(encoding="utf-8"), Loader=UniqueLoader)


def number(value, name, *, minimum=0, integer=False):
    if (
        type(value) not in ((int,) if integer else (int, float))
        or not math.isfinite(value)
        or value < minimum
    ):
        raise ValueError(f"niepoprawne {name}")
    return value


@dataclass(frozen=True)
class MetricSettings:
    min_n: int = 10
    window_s: int = 7200
    analysis_start_s: int = 18000
    analysis_end_s: int = 82800
    position_bins: int = 10
    min_headway_s: int = 180
    max_headway_s: int = 3600

    def __post_init__(self):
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
class Variant:
    name: str
    layover_factor: float = 1.0
    overrides: dict[str, float] = field(default_factory=dict)

    def __post_init__(self):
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
        if self.name == "baseline" and (self.layover_factor != 1 or self.overrides):
            raise ValueError("baseline bez interwencji")


@dataclass(frozen=True)
class ScenarioProtocol:
    name: str
    snapshot: Path
    registry: Path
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

    def __post_init__(self):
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
        } or self.engine not in {"fast", "simpy"}:
            raise ValueError("nieobsługiwany model/silnik")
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
        if self.engine == "fast" and any(
            v.overrides.get("gamma", 0) != 0 for v in self.variants
        ):
            raise ValueError("fast wymaga gamma=0")


def replication_seeds(base_seed: int, n: int) -> tuple[int, ...]:
    number(base_seed, "base_seed", integer=True)
    number(n, "n", minimum=1, integer=True)
    return tuple(
        int(s.generate_state(1, dtype=np.uint64)[0])
        for s in np.random.SeedSequence(base_seed).spawn(n)
    )


def load_protocol(path: Path, config: Path) -> ScenarioProtocol:
    raw = read_yaml(path)
    defaults = read_yaml(config).get("scenarios", {})
    values = defaults | raw
    values["metrics"] = MetricSettings(
        **(defaults.get("metrics", {}) | raw.get("metrics", {}))
    )
    values["variants"] = tuple(Variant(**v) for v in values["variants"])
    values["routes"] = tuple(map(str, values["routes"]))
    values["days"] = tuple(map(str, values["days"]))
    for key in ("snapshot", "registry"):
        p = Path(values[key])
        values[key] = p if p.is_absolute() else ROOT / p
    return ScenarioProtocol(**values)
