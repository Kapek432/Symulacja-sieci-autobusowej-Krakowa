"""Ocena niezmiennych kandydatów interakcji M3, bez ponownego dopasowania."""

import json
from dataclasses import replace
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.interaction_study import load_variant
from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.split import identifier
from krakbus.config import ROOT
from krakbus.sim.interactions import simulate_with_interactions


def predict_interaction(inputs, protocol, variant):
    """Generuje predykcje wariantu interakcji z przypiętego artefaktu.

    Args:
        inputs: Zweryfikowane wejścia walidacji: sieci dzienne, obserwacje, trening i
            rejestr modeli.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.
        variant: Identyfikator wariantu modelu lub ablacji.

    Returns:
        Zdarzenia wszystkich replikacji z etykietami kohort i wariantu; pusta ramka przy
        braku kursów.
    """
    if not protocol.interaction_artifact or protocol.model_mode == "spatial_loo":
        raise ValueError(
            "wariant interakcji wymaga osobnego artefaktu M3 i oceny czasowej"
        )
    root = Path(protocol.interaction_artifact)
    if not root.is_absolute():
        root = ROOT / root
    record = verify_snapshot(root)
    expected = inputs.fingerprints.get("interactions")
    if expected is not None and sha256(root / "snapshot.json") != expected:
        raise ValueError("zmieniona tożsamość artefaktu interakcji")
    origin = json.loads((root / "inputs/training-snapshot.json").read_text())
    model = yaml.safe_load((inputs.registry.root / "global.yaml").read_text())
    if calibration_identity(origin) != model["calibration"]["calibration_identity"]:
        raise ValueError("wariant interakcji korzystał z innych danych calib")
    if set(protocol.routes) - set(record["metadata"]["contract"]["routes"]):
        raise ValueError("wariant interakcji nie pokrywa linii protokołu")
    name = identifier(variant.split(":", 1)[1])
    config, policy = load_variant(root / "variants" / (name + ".yaml"))
    config = replace(config, boundary="observed")
    engine = (
        "fast" if config.model.gamma == 0 and policy.blocking_gain == 0 else "simpy"
    )
    frames = []
    for _, days in protocol.cohorts:
        for day in days:
            net = inputs.networks[day]
            if not net.trips.route_id.astype(str).isin(protocol.routes).any():
                continue
            for seed in protocol.seeds:
                day_seed = CalibrationContext.day_seed(seed, day)
                ends = inputs.boundary.draw(net, list(protocol.routes), day_seed)
                events, _ = simulate_with_interactions(
                    net,
                    config,
                    list(protocol.routes),
                    day_seed,
                    ends,
                    policy,
                    engine=engine,
                )
                frames.append(
                    events.assign(
                        replication=seed,
                        variant=variant,
                        cohort=protocol.cohort_for(day),
                        model_mode=protocol.model_mode,
                        engine=engine,
                        source_artifact_sha256=sha256(root / "snapshot.json"),
                    )
                )
    return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
