"""Parametry symulacji z `configs/sim.yaml`."""

import math
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from krakbus.config import ROOT

DEFAULT_SIM_CONFIG = ROOT / "configs" / "sim.yaml"
OFF_PEAK = "poza"
SPATIAL = ("independent",)
BOUNDARY = ("observed", "delta")


@dataclass(frozen=True)
class UParams:
    """Parametry wspólnego zakłócenia odcinka w kolejnych oknach.

    Attributes:
        spatial: Wariant zależności przestrzennej; obsługiwany jest independent.
        window_s: Szerokość okna czasu rozkładowego w sekundach.
        sigma_s: Stacjonarne odchylenie standardowe u w sekundach.
        rho: Bezwymiarowa korelacja AR(1) sąsiednich okien.
    """

    spatial: str
    window_s: int
    sigma_s: float
    rho: float


@dataclass(frozen=True)
class EtaParams:
    """Parametry indywidualnego szumu o rozkładzie t-Studenta.

    Attributes:
        df: Liczba stopni swobody rozkładu.
        scale_s: Mnożnik losowania w sekundach; nie jest odchyleniem standardowym.
    """

    df: float
    scale_s: float


@dataclass(frozen=True)
class LoopParams:
    """Parametry przekazywania opóźnienia między kursami bloku.

    Attributes:
        l_min_s: Minimalny wymagany postój na pętli w sekundach.
        delta_mean_s: Średnie resztkowe opóźnienie odjazdu w sekundach.
        delta_sd_s: Odchylenie standardowe resztkowego opóźnienia w sekundach.
    """

    l_min_s: float
    delta_mean_s: float
    delta_sd_s: float


@dataclass(frozen=True)
class RouteParams:
    """Lokalne parametry linii przy wspólnym efekcie dnia i polu u.

    Attributes:
        drift_s_per_min: Przyrost opóźnienia w sekundach na minutę jazdy według pory.
        eta: Parametry indywidualnego szumu linii.
        loop: Parametry reguły pętli dla rozpoczynanego kursu.
    """

    drift_s_per_min: dict[str, float]
    eta: EtaParams
    loop: LoopParams


@dataclass(frozen=True)
class ModelParams:
    """Parametry równań opóźnienia i opcjonalnej chronologii przejazdu.

    Attributes:
        periods: Nazwa pory -> para godzin początku i końca, przedział [początek,
            koniec).
        drift_s_per_min: Dryf w sekundach na minutę, w tym wpis poza dla pozostałych
            godzin.
        day_effect_sd_s: Odchylenie wspólnego efektu dnia w sekundach na odcinek.
        u: Parametry wspólnego zakłócenia odcinka.
        eta: Domyślne parametry szumu indywidualnego.
        loop: Domyślne parametry reguły pętli.
        gamma: Bezwymiarowe wzmocnienie błędu odstępu między autobusami.
        routes: Identyfikator linii -> lokalne parametry zastępujące drift, eta i loop.
        min_travel_s: Dodatni minimalny czas przejazdu w sekundach; None wybiera legacy.
        not_before_schedule: Czy każdy kurs zaczyna się najwcześniej o godzinie
            rozkładowej. False służy wyłącznie odtworzeniu historycznego wariantu.

    Raises:
        ValueError: Minimum przejazdu nie jest skończone i dodatnie ani None.
    """

    periods: dict[str, tuple[int, int]]
    drift_s_per_min: dict[str, float]
    day_effect_sd_s: float
    u: UParams
    eta: EtaParams
    loop: LoopParams
    gamma: float
    routes: dict[str, RouteParams] = field(default_factory=dict)
    min_travel_s: float | None = None
    not_before_schedule: bool = True

    def __post_init__(self) -> None:
        """Sprawdza opcjonalne minimum czasu przejazdu.

        Raises:
            ValueError: Minimum nie jest skończone i dodatnie ani None.
        """
        if type(self.not_before_schedule) is not bool:
            raise ValueError("not_before_schedule musi być bool")
        if self.min_travel_s is not None and (
            not math.isfinite(self.min_travel_s) or self.min_travel_s <= 0
        ):
            raise ValueError(
                "min_travel_s musi być skończone i dodatnie albo null (legacy)"
            )

    @property
    def variant(self) -> str:
        """Zwraca nazwę wariantu wynikającą z ograniczenia czasu przejazdu.

        Returns:
            Nazwa bazowa legacy albo chronological-v1 oraz sufiks
            scheduled-start-v2, gdy obowiązuje czekanie na początku kursu.
        """
        base = "legacy" if self.min_travel_s is None else "chronological-v1"
        return base + "-scheduled-start-v2" if self.not_before_schedule else base


@dataclass(frozen=True)
class SimConfig:
    """Konfiguracja zakresów i pojedynczego przebiegu.

    Attributes:
        scopes: Nazwa zakresu -> lista linii albo None dla całej sieci.
        model: Parametry modelu opóźnienia.
        boundary: observed dla obserwacji poprzednika albo delta dla szumu pętli.
        seed: Domyślne ziarno generatora.
    """

    scopes: dict[str, list[str] | None]
    model: ModelParams
    boundary: str
    seed: int


def _model(raw: dict, periods: dict[str, tuple[int, int]]) -> ModelParams:
    """Konwertuje słownik YAML na globalne parametry modelu.

    Args:
        raw: Sekcja model z parametrami globalnymi i opcjonalnymi routes.
        periods: Nazwa pory -> para godzin początku i końca.

    Returns:
        ModelParams; czasy są w sekundach, dryf w s/min, gamma i rho bezwymiarowe.

    Raises:
        ValueError: Niepoprawne minimum przejazdu lub lokalne parametry linii.
    """
    u, eta, loop = raw["u"], raw["eta"], raw["loop"]
    return ModelParams(
        periods=periods,
        drift_s_per_min={k: float(v) for k, v in raw["drift_s_per_min"].items()},
        day_effect_sd_s=float(raw["day_effect_sd_s"]),
        u=UParams(
            spatial=str(u["spatial"]),
            window_s=int(u["window_s"]),
            sigma_s=float(u["sigma_s"]),
            rho=float(u["rho"]),
        ),
        eta=EtaParams(df=float(eta["df"]), scale_s=float(eta["scale_s"])),
        loop=LoopParams(
            l_min_s=float(loop["l_min_s"]),
            delta_mean_s=float(loop["delta_mean_s"]),
            delta_sd_s=float(loop["delta_sd_s"]),
        ),
        gamma=float(raw["gamma"]),
        not_before_schedule=raw.get("not_before_schedule", True),
        min_travel_s=(
            None if raw.get("min_travel_s") is None else float(raw["min_travel_s"])
        ),
        routes={
            str(route): _route(local, periods)
            for route, local in raw.get("routes", {}).items()
        },
    )


def _route(raw: dict, periods: dict[str, tuple[int, int]]) -> RouteParams:
    """Konwertuje i sprawdza pełne lokalne parametry jednej linii.

    Args:
        raw: Sekcja linii zawierająca dokładnie drift_s_per_min, eta i loop.
        periods: Nazwy pór wymagane obok wartości poza.

    Returns:
        RouteParams bez lokalnych kopii wspólnego u, efektu dnia lub gamma.

    Raises:
        ValueError: Niepełne pola/pory, nieskończone wartości, niedodatnie df
            lub ujemne skale, minimum postoju albo odchylenie delta.
    """
    if set(raw) != {"drift_s_per_min", "eta", "loop"}:
        raise ValueError(
            "lokalne routes wymagają wyłącznie pełnego drift/eta/loop; u/e_d/gamma są wspólne"
        )
    drift = {k: float(v) for k, v in raw["drift_s_per_min"].items()}
    if set(drift) != set(periods) | {OFF_PEAK}:
        raise ValueError("niepełne lokalne pory dryfu")
    eta = EtaParams(**{k: float(v) for k, v in raw["eta"].items()})
    loop = LoopParams(**{k: float(v) for k, v in raw["loop"].items()})
    if (
        not all(
            math.isfinite(v)
            for v in [
                *drift.values(),
                eta.df,
                eta.scale_s,
                loop.l_min_s,
                loop.delta_mean_s,
                loop.delta_sd_s,
            ]
        )
        or eta.df <= 0
        or eta.scale_s < 0
        or loop.l_min_s < 0
        or loop.delta_sd_s < 0
    ):
        raise ValueError("niepoprawne lokalne skale/df/pętla")
    return RouteParams(drift, eta, loop)


def local_params(model: ModelParams, route: str) -> RouteParams | ModelParams:
    """Wybiera parametry linii z globalnym zestawem jako wartością domyślną.

    Args:
        model: Parametry globalne z opcjonalnymi wpisami routes.
        route: Identyfikator linii porównywany jako tekst.

    Returns:
        Lokalne parametry linii albo cały model, gdy brak wpisu.
    """
    return model.routes.get(str(route), model)


def load_sim_config(path: Path = DEFAULT_SIM_CONFIG) -> SimConfig:
    """Wczytuje i sprawdza konfigurację symulacji.

    Args:
        path: Plik YAML z scopes, periods, model, boundary i seed.

    Returns:
        Niezmienna konfiguracja z czasami w sekundach, dryfem w s/min
        oraz godzinowymi przedziałami pór dnia.

    Raises:
        ValueError: Nieznany wariant u.spatial lub boundary, brak dryfu dla pory,
            niepoprawne minimum przejazdu albo niepełne lub niepoprawne parametry linii.
    """
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    periods = {k: (int(v[0]), int(v[1])) for k, v in raw["periods"].items()}
    model = _model(raw["model"], periods)
    if model.u.spatial not in SPATIAL:
        raise ValueError(f"u.spatial = {model.u.spatial}; dostepne: {SPATIAL}")
    if raw["boundary"] not in BOUNDARY:
        raise ValueError(f"boundary = {raw['boundary']}; dostepne: {BOUNDARY}")
    missing = (set(periods) | {OFF_PEAK}) - set(model.drift_s_per_min)
    if missing:
        raise ValueError(f"brak drift_s_per_min dla por: {sorted(missing)}")
    scopes = {
        k: None if v is None else [str(r) for r in v] for k, v in raw["scopes"].items()
    }
    return SimConfig(
        scopes=scopes, model=model, boundary=raw["boundary"], seed=int(raw["seed"])
    )
