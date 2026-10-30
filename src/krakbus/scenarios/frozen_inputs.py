"""Wejścia scenariuszy z osobnych zamrożonych migawek calib i oceny."""

from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import yaml

from krakbus.calib.empirical_boundary import EmpiricalBoundary
from krakbus.calib.snapshot import load_network, sha256, verify_snapshot
from krakbus.scenarios.frequency import variant_plan
from krakbus.scenarios.protocol import FrozenModelSource
from krakbus.sim.network import Network
from krakbus.sim.params import SimConfig, load_sim_config


@dataclass
class FrozenScenarioSource:
    """Przygotowane źródła bez pozornego rejestru modeli.

    Attributes:
        networks: Data ISO -> pełna sieć dnia oceny.
        plan: Wybrane zdarzenia z kluczami kursu i sekwencji oraz czasami [s].
        boundary: Bank opóźnień końcowych pochodzący tylko z calib.
        stops: Opcjonalne dane geograficzne; brak danych oznacza pustą ramkę.
        fingerprints: SHA wejść używane do identyfikacji uruchomienia.
    """

    networks: dict[str, Network]
    plan: pd.DataFrame
    boundary: EmpiricalBoundary
    stops: pd.DataFrame
    fingerprints: dict


def load_frozen_source(
    snapshot: Path,
    spec: FrozenModelSource,
    routes: tuple[str, ...],
    days: tuple[str, ...],
) -> tuple[FrozenScenarioSource, SimConfig, dict]:
    """Weryfikuje źródła i przygotowuje sieci oceny oraz bank treningowy.

    Args:
        snapshot: Migawka calib z sieciami i boundary.parquet.
        spec: Oczekiwane SHA manifestów, modelu i nazwa kontekstu.
        routes: Linie symulowane; muszą istnieć każdego dnia.
        days: Unikalne dni oceny ISO, poza listą calib.

    Returns:
        Źródło wejść, zamrożona konfiguracja i pochodzenie modelu każdej linii.
        Bank zawiera opóźnienia końcowe [s] tylko z treningowych dni/linii.

    Raises:
        ValueError: Niezgodny SHA, rodzic treningu, split, zakres lub model bez
            dodatniego minimum czasu jazdy i gamma=0.
    """
    train = verify_snapshot(snapshot)
    evaluation = verify_snapshot(spec.evaluation_snapshot)
    for path, expected in [
        (snapshot / "snapshot.json", spec.training_sha),
        (spec.evaluation_snapshot / "snapshot.json", spec.evaluation_sha),
        (spec.model_path, spec.model_sha),
    ]:
        if sha256(path) != expected:
            raise ValueError(f"niezgodny SHA źródła: {path.name}")
    parent = spec.evaluation_snapshot / "training-snapshot.json"
    if (
        not parent.is_file()
        or parent.read_bytes() != (snapshot / "snapshot.json").read_bytes()
    ):
        raise ValueError("niezgodny rodzic treningowy oceny")
    calib_days = train["metadata"]["split"]["calib"]
    if train["metadata"]["split"] != evaluation["metadata"]["split"]:
        raise ValueError("niezgodny split źródeł")
    valid_days = evaluation["metadata"]["split"]["valid"]
    if (
        not days
        or len(set(days)) != len(days)
        or set(days) - set(valid_days)
        or set(days) & set(calib_days)
    ):
        raise ValueError("niezgodne dni oceny")
    if (
        not routes
        or set(routes) - set(train["metadata"]["routes"])
        or set(routes) - set(evaluation["metadata"]["routes"])
    ):
        raise ValueError("linie poza zakresem źródeł")
    raw_model = yaml.safe_load(spec.model_path.read_text())
    provenance = raw_model.get("provenance", {})
    declared_training = provenance.get("training_snapshot_sha256")
    if (declared_training is not None and declared_training != spec.training_sha) or (
        spec.label == "candidate" and declared_training is None
    ):
        raise ValueError("niezgodne lub brakujące pochodzenie treningu modelu")
    cfg = load_sim_config(spec.model_path)
    if cfg.model.gamma != 0 or cfg.model.min_travel_s is None:
        raise ValueError("operational wymaga gamma=0 i dodatniego minimum jazdy")
    networks = {day: load_network(spec.evaluation_snapshot, day) for day in days}
    plans = []
    for net in networks.values():
        if set(routes) - set(net.trips.route_id.astype(str)):
            raise ValueError("nieaktywna linia w dniu oceny")
        plan = variant_plan(net)
        plans.append(plan.loc[plan.route_id.astype(str).isin(routes)])
    training_nets = {day: load_network(snapshot, day) for day in calib_days}
    ends = pd.read_parquet(snapshot / "boundary.parquet")
    context = SimpleNamespace(
        networks=training_nets,
        end_delays={
            day: ends.loc[ends.service_date.eq(day)].set_index("trip_id").arr_delay_s
            for day in calib_days
        },
    )
    bank = EmpiricalBoundary.from_context(
        context, routes, (), {r: "pooled" for r in routes}
    )
    stops = (
        pd.read_parquet(spec.evaluation_snapshot / "stops.parquet")
        if "stops.parquet" in evaluation["files"]
        else pd.DataFrame(columns=["stop_id", "stop_name", "stop_lat", "stop_lon"])
    )
    data = FrozenScenarioSource(
        networks,
        pd.concat(plans, ignore_index=True),
        bank,
        stops,
        {
            "training": spec.training_sha,
            "evaluation": spec.evaluation_sha,
            "model": spec.model_sha,
        },
    )
    return (
        data,
        replace(cfg, boundary="observed"),
        {r: f"frozen_file:{spec.label}" for r in routes},
    )
