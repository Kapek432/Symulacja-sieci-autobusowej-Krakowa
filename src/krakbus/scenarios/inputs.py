"""Wejścia M5 z zamrożonego rejestru i banku calib M4."""

from dataclasses import dataclass, field, replace
from pathlib import Path

from krakbus.calib.snapshot import sha256
from krakbus.scenarios.frequency import FrequencyPlan, prepare_frequency
from krakbus.scenarios.frequency_noise import validate_frequency_horizon
from krakbus.scenarios.frozen_inputs import FrozenScenarioSource
from krakbus.scenarios.protocol import ScenarioProtocol
from krakbus.validation.inputs import Inputs, load_inputs
from krakbus.validation.protocol import load_protocol


@dataclass
class ScenarioInputs:
    """Zamrożone wejścia modelu i przygotowane rozkłady wariantów.

    Attributes:
        source: Wejścia walidacji obejmujące sieci dni, bank brzegowy i plan.
        cfg: Konfiguracja modelu z empirycznym warunkiem brzegowym.
        origins: Pochodzenie modeli rozwiązanych dla linii.
        frequency: Para (dzień, nazwa wariantu) -> przygotowany FrequencyPlan.
    """

    source: Inputs | FrozenScenarioSource
    cfg: object
    origins: dict
    frequency: dict[tuple[str, str], FrequencyPlan] = field(default_factory=dict)
    operational_targets: dict[tuple[str, str], object] = field(default_factory=dict)

    @property
    def networks(self):
        """Udostępnia sieci dni indeksowane datą obsługi ISO.

        Returns:
            Obiekt source.networks, przekazywany bez kopiowania.
        """
        return self.source.networks

    @property
    def boundary(self):
        """Udostępnia bank empirycznych opóźnień końca kursu do losowania warunku brzegowego.

        Returns:
            Obiekt source.boundary, przekazywany bez kopiowania.
        """
        return self.source.boundary

    @property
    def plan(self):
        """Udostępnia wspólny plan zdarzeń bazowej sieci dla dni eksperymentu.

        Returns:
            Obiekt source.plan, przekazywany bez kopiowania.
        """
        return self.source.plan

    @property
    def fingerprints(self):
        """Udostępnia słownik odcisków wejść używany do identyfikacji eksperymentu.

        Returns:
            Obiekt source.fingerprints, przekazywany bez kopiowania.
        """
        return self.source.fingerprints


def load_scenario_inputs(protocol: ScenarioProtocol, config: Path) -> ScenarioInputs:
    """Wczytuje zamrożone modele i bank kalibracyjny oraz audytuje warianty.

    Obserwacje ocenianych dni nie sterują interwencjami. Podział kalibracyjny
    pochodzi ze snapshotu M4; aktywność linii wynika z planu każdego dnia.

    Args:
        protocol: Protokół scenariusza ze snapshotem, rejestrem, dniami i wariantami.
        config: Ścieżka konfiguracji podstawowego protokołu walidacji.

    Returns:
        Wejścia z sieciami dni, modelami linii, bankiem brzegowym i rozkładami S3.

    Raises:
        ValueError: Nieaktywna wymagana linia, gamma dla fast, brak ekspozycji
            lub niezgodna geometria, horyzont albo obieg wariantu.
    """
    if protocol.frozen_model is not None:
        from krakbus.scenarios.frozen_inputs import load_frozen_source

        source, cfg, origins = load_frozen_source(
            protocol.snapshot, protocol.frozen_model, protocol.routes, protocol.days
        )
        source.fingerprints["config"] = sha256(config)
        from krakbus.scenarios.priority import prepare_priority
        from krakbus.sim.holding import prepare_holding

        result = ScenarioInputs(source, cfg, origins)
        for day, net in result.networks.items():
            for kind, prepare in [
                ("holding", prepare_holding),
                ("priority", prepare_priority),
            ]:
                policy = next(
                    (getattr(v, kind) for v in protocol.variants if getattr(v, kind)),
                    None,
                )
                if policy:
                    result.operational_targets[day, kind] = prepare(net, policy)
        from krakbus.scenarios.operational_metrics import prepare_regions
        from krakbus.sim.holding import HoldPoint

        holding_policy = next((v.holding for v in protocol.variants if v.holding), None)
        priority_policy = next(
            (v.priority for v in protocol.variants if v.priority), None
        )
        points = (
            holding_policy.points
            if holding_policy
            else tuple(
                HoldPoint(s.route_id, s.direction_id, s.to_stop)
                for s in priority_policy.segments
            )
            if priority_policy
            else ()
        )
        for day, net in result.networks.items():
            result.operational_targets[day, "regions"] = prepare_regions(net, points)
        return result
    base = load_protocol(config)
    # Konfiguracja treningu wskazuje tożsamość danych i empiryczny bank kalibracyjny.
    from krakbus.calib.snapshot import verify_snapshot

    meta = verify_snapshot(protocol.snapshot)["metadata"]
    valid = set(meta["split"]["valid"])
    cohorts = tuple(
        (name, tuple(d for d in protocol.days if (d in valid) == (name == "valid")))
        for name in ("valid", "out_of_time")
    )
    p = replace(
        base,
        routes=protocol.routes,
        cohorts=cohorts,
        seeds=(1,),
        variants=("m3",),
        model_mode=protocol.model_mode,
        calibration_days=tuple(meta["split"]["calib"]),
    )
    source = load_inputs(protocol.snapshot, protocol.registry, p)
    # Do symulacji potrzebna jest aktywność linii z rozkładu. Obserwacje służą ocenie.
    if source.statuses.n_planned.eq(0).any():
        raise ValueError("brak aktywnej wymaganej linii w dniu scenariusza")
    cfg, origins = source.registry.resolve(protocol.routes)
    if protocol.engine == "fast" and cfg.model.gamma != 0:
        raise ValueError("fast wymaga gamma=0")
    from krakbus.scenarios.shocks import resolve_shocks, shock_exposure

    for day in protocol.days:
        net = source.networks[day]
        for variant in protocol.variants:
            resolve_shocks(net, cfg.model, variant.shocks)
            if variant.shocks:
                exposed = shock_exposure(net, variant.shocks)
                if not exposed.route_id.astype(str).isin(protocol.routes).any():
                    raise ValueError("brak eksponowanych kursów w zakresie/oknie")
    source.fingerprints["config"] = sha256(config)
    frequency = {}
    for day in protocol.days:
        for variant in protocol.variants:
            if variant.frequency:
                prepared = prepare_frequency(
                    source.networks[day], variant.frequency, protocol.routes
                )
                validate_frequency_horizon(source.networks[day], prepared.network)
                frequency[day, variant.name] = prepared
    return ScenarioInputs(source, replace(cfg, boundary="observed"), origins, frequency)
