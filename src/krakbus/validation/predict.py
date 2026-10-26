"""Predykcje zamrożonego DES bez obserwacji ocenianego dnia na wejściu."""

from dataclasses import replace
from pathlib import Path

import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.registry import require_loo_freeze
from krakbus.calib.snapshot import verify_snapshot
from krakbus.config import ROOT
from krakbus.sim.boundary import boundary_starts
from krakbus.sim.fast import run_fast
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import simulate, to_events
from krakbus.validation.ablations import (
    VARIANTS,
    estimate_day_effect,
    remap_noise,
    transform_network,
    transform_noise,
)
from krakbus.validation.inputs import Inputs
from krakbus.validation.protocol import Protocol


def simulate_variant(net, cfg, routes, day_seed, ends, variant, *, day_effect=None):
    """Symuluje wariant DES z tymi samymi losowaniami dopasowanymi po kluczach.

    Args:
        net: Sieć rozkładowa jednego dnia obsługi z kolejnością kursów i przystanków.
        cfg: Konfiguracja progów i ścieżek przetwarzania.
        routes: Identyfikatory linii przeznaczonych do symulacji.
        day_seed: Seed losowania przypisany do konkretnego dnia obsługi.
        ends: Opóźnienia końcowe poprzedników kursów w sekundach, używane jako warunki
            brzegowe.
        variant: Identyfikator wariantu modelu lub ablacji.
        day_effect: Warunkowy efekt dnia w sekundach; wymagany dla `m3_known_day`.

    Returns:
        Zdarzenia symulacji z opóźnieniami w sekundach; wariant warunkowy dodaje
        `conditional` i `e_d_s`.

    Raises:
        ValueError: Gdy model fast ma niezerową intensywność interakcji gamma lub
            ablacja jest niepoprawna.
    """
    if cfg.model.gamma != 0:
        raise ValueError("ablacje fast wymagają gamma=0")
    if variant == "m3":
        return simulate(net, cfg, routes, "validation", day_seed, "fast", ends)[0]
    target = transform_network(net, variant)
    noise = remap_noise(draw_noise(net, cfg.model, day_seed), net, target)
    noise = transform_noise(noise, variant, day_effect=day_effect)
    selected = select_trips(target, routes)
    starts = boundary_starts(target, selected, noise, cfg.model, ends)
    delay = run_fast(target, selected, noise, cfg.model, starts)
    events = to_events(
        target,
        selected,
        delay,
        f"{net.service_date}_validation_fast_s{day_seed}",
        day_seed,
    )
    if variant == "m3_known_day":
        events = events.assign(conditional=True, e_d_s=day_effect)
    return events


def predict_des(inputs: Inputs, protocol: Protocol, *, variant: str) -> pd.DataFrame:
    """Tworzy predykcje DES lub odczytuje zamrożone wyniki przestrzennego LOO.

    Args:
        inputs: Zweryfikowane wejścia walidacji: sieci dzienne, obserwacje, trening i
            rejestr modeli.
        protocol: Zamrożony protokół dni, wariantów, seedów i progów liczebności.
        variant: Identyfikator wariantu modelu lub ablacji.

    Returns:
        Zdarzenia wszystkich kohort i seedów z etykietami wariantu; brak kursów daje
        pustą ramkę o zdefiniowanych kolumnach.

    Raises:
        ValueError: Gdy wariant, model, seedy lub zamrożone dni oceny są niezgodne.
    """
    if variant.startswith("interaction:"):
        from krakbus.validation.interaction_variants import predict_interaction

        return predict_interaction(inputs, protocol, variant)
    if variant not in VARIANTS:
        raise ValueError(f"nieznany wariant DES: {variant}")
    if protocol.model_mode == "spatial_loo":
        if variant != "m3":
            raise ValueError("LOO używa wyłącznie oryginalnych zamrożonych predykcji")
        import yaml

        require_loo_freeze(inputs.registry, protocol.routes)
        freeze = yaml.safe_load((inputs.registry.root / "loo_freeze.yaml").read_text())
        artifact = Path(freeze["artifact"])
        if not artifact.is_absolute():
            artifact = ROOT / artifact
        verify_snapshot(artifact)
        prediction_meta = verify_snapshot(artifact / "predictions")["metadata"]
        if tuple(prediction_meta["seeds"]) != protocol.seeds:
            raise ValueError("seedy muszą zgadzać się z zamrożoną prognozą LOO")
        events = pd.read_parquet(artifact / "predictions/events.parquet")
        days = {d for _, ds in protocol.cohorts for d in ds}
        if days - set(events.service_date):
            raise ValueError("zamrożone predykcje nie pokrywają dni oceny LOO")
        events = events.loc[
            events.service_date.isin(days)
            & events.route_id.astype(str).isin(protocol.routes)
        ].copy()
    else:
        cfg, _ = inputs.registry.resolve(protocol.routes)
        cfg = replace(cfg, boundary="observed")
        if cfg.model.gamma != 0:
            raise ValueError("bazowy protokół fast wymaga gamma=0")
        frames = []
        effects = (
            estimate_day_effect(cfg, inputs.plan, inputs.observed).set_index(
                "service_date"
            )
            if variant == "m3_known_day"
            else None
        )
        for _, days in protocol.cohorts:
            for day in days:
                net = inputs.networks[day]
                if not net.trips.route_id.astype(str).isin(protocol.routes).any():
                    continue
                for seed in protocol.seeds:
                    day_seed = CalibrationContext.day_seed(seed, day)
                    ends = inputs.boundary.draw(net, list(protocol.routes), day_seed)
                    effect = (
                        float(effects.loc[day, "e_d_s"])
                        if effects is not None
                        else None
                    )
                    ev = simulate_variant(
                        net,
                        cfg,
                        list(protocol.routes),
                        day_seed,
                        ends,
                        variant,
                        day_effect=effect,
                    )
                    frames.append(ev.assign(replication=seed))
        events = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if events.empty:
        return pd.DataFrame(
            columns=[
                "service_date",
                "trip_id",
                "stop_sequence",
                "route_id",
                "arr_delay_s",
                "dep_delay_s",
                "replication",
                "variant",
                "cohort",
                "model_mode",
            ]
        )
    return events.assign(
        variant=variant,
        model_mode=protocol.model_mode,
        cohort=events.service_date.map(protocol.cohort_for),
    )
