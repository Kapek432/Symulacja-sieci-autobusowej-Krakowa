"""Wejścia M5 z zamrożonego rejestru i banku calib M4."""

from dataclasses import dataclass, field, replace
from pathlib import Path

from krakbus.calib.snapshot import sha256
from krakbus.scenarios.frequency import FrequencyPlan, prepare_frequency
from krakbus.scenarios.frequency_noise import validate_frequency_horizon
from krakbus.scenarios.protocol import ScenarioProtocol
from krakbus.validation.inputs import Inputs, load_inputs
from krakbus.validation.protocol import load_protocol


@dataclass
class ScenarioInputs:
    source: Inputs
    cfg: object
    origins: dict
    frequency: dict[tuple[str, str], FrequencyPlan] = field(default_factory=dict)

    @property
    def networks(self):
        return self.source.networks

    @property
    def boundary(self):
        return self.source.boundary

    @property
    def plan(self):
        return self.source.plan

    @property
    def fingerprints(self):
        return self.source.fingerprints


def load_scenario_inputs(protocol: ScenarioProtocol, config: Path) -> ScenarioInputs:
    base = load_protocol(config)
    # M4 controls the training identity and selects the empirical calib bank.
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
    # Only activity is mandatory; evaluation observations do not drive M5.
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
