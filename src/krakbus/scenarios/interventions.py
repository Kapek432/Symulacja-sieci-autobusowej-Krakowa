"""Czyste interwencje i sparowane realizacje bez obserwacji ocenianego dnia."""

from dataclasses import replace

import numpy as np

from krakbus.calib.context import CalibrationContext
from krakbus.scenarios.frequency_noise import remap_frequency_noise
from krakbus.scenarios.protocol import replication_seeds
from krakbus.scenarios.shocks import apply_shocks
from krakbus.sim.boundary import boundary_starts
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import ENGINES, to_events


def _override(params, key, value):
    """Zastępuje parametr globalny lub pojedynczą wartość zagnieżdżoną.

    Args:
        params: Obiekt parametrów obsługiwany przez dataclasses.replace.
        key: Nazwa pola lub ścieżka section.leaf.
        value: Nowa wartość w jednostce zastępowanego parametru.

    Returns:
        Nowy obiekt parametrów bez modyfikacji wejściowego obiektu.

    Raises:
        ValueError: Nieznana pora przy zmianie dryfu.
    """
    if "." not in key:
        return replace(params, **{key: value})
    section, leaf = key.split(".", 1)
    current = getattr(params, section)
    if section == "drift_s_per_min":
        if leaf not in current:
            raise ValueError(f"nieznana pora {leaf}")
        return replace(params, **{section: current | {leaf: value}})
    return replace(params, **{section: replace(current, **{leaf: value})})


def apply_variant(net, cfg, variant, routes):
    """Stosuje mnożnik zapasu pętli i nadpisania parametrów modelu.

    Zmiana zapasu dotyczy istniejących nieujemnych przerw z poprzednikiem;
    nie przesuwa rozkładu. Nadpisania drift, eta i loop obejmują też parametry linii.

    Args:
        net: Sieć bazowa.
        cfg: Konfiguracja bazowego modelu.
        variant: Wariant ze współczynnikiem zapasu i mapą nadpisań.
        routes: Linie objęte zmianą zapasu.

    Returns:
        Sieć, konfiguracja i diagnostyka rezerw z eligible, effective_reserve_s,
        change_s i changed; wielkości czasowe wyrażone są w sekundach.

    Raises:
        ValueError: Nadpisanie wskazuje nieznaną porę dryfu.
    """
    trips = net.trips.copy(deep=True)
    chosen = trips.route_id.astype(str).isin(routes)
    eligible = (
        chosen
        & trips.prev_trip.notna()
        & np.isfinite(trips.layover_in_s)
        & trips.layover_in_s.ge(0)
    )
    diag = trips.loc[chosen, ["route_id", "prev_trip", "layover_in_s"]].copy()
    diag["eligible"] = eligible.loc[chosen]
    trips.loc[eligible, "layover_in_s"] *= variant.layover_factor
    diag["effective_reserve_s"] = trips.loc[chosen, "layover_in_s"]
    diag["change_s"] = diag.effective_reserve_s - diag.layover_in_s
    diag["changed"] = diag.eligible & diag.change_s.ne(0)
    diag = diag.reset_index().assign(
        variant=variant.name, service_date=net.service_date
    )
    model = cfg.model
    for key, value in variant.overrides.items():
        model = _override(model, key, value)
        if key.startswith(("drift_s_per_min.", "eta.", "loop.")):
            model = replace(
                model,
                routes={r: _override(p, key, value) for r, p in model.routes.items()},
            )
    return replace(net, trips=trips), replace(cfg, model=model), diag


def simulate_pair(inputs, protocol, day, replication):
    """Symuluje wszystkie warianty jednej sparowanej replikacji dnia.

    Wspólne liczby losowe (CRN) i empiryczny warunek brzegowy ograniczają szum
    różnic wariantów. Zmiany topologii dopasowują losowania po tożsamości zdarzeń.

    Args:
        inputs: Zamrożone wejścia scenariusza i przygotowane sieci częstotliwości.
        protocol: Protokół określający warianty, linie, silnik i seedy.
        day: Dzień obsługi ISO obecny w inputs.networks.
        replication: Indeks replikacji od zera.

    Returns:
        Słownik nazwa wariantu -> ramka zdarzeń z kolumnami replication i variant.

    Raises:
        ValueError: Niezgodne zakłócenie, topologia lub wymagania silnika.
    """
    net = inputs.networks[day]
    seed = CalibrationContext.day_seed(
        replication_seeds(protocol.base_seed, protocol.replications)[replication], day
    )
    # Para wariantów współdzieli ziarno dnia i losowanie końców poprzedników (CRN).
    ends = inputs.boundary.draw(net, list(protocol.routes), seed)
    base_noise = draw_noise(net, inputs.cfg.model, seed)
    frames = {}
    for variant in protocol.variants:
        target, cfg, _ = apply_variant(net, inputs.cfg, variant, protocol.routes)
        noise = draw_noise(net, cfg.model, seed) if variant.overrides else base_noise
        if variant.frequency:
            target = inputs.frequency[day, variant.name].network
            noise = remap_frequency_noise(net, target, base_noise, cfg.model, seed)
        selected = select_trips(target, list(protocol.routes))
        noise = apply_shocks(noise, target, cfg.model, variant.shocks)
        starts = boundary_starts(target, selected, noise, cfg.model, ends)
        delay = ENGINES[protocol.engine](target, selected, noise, cfg.model, starts)
        events = to_events(
            target, selected, delay, f"{day}_{variant.name}_{replication}", seed
        )
        frames[variant.name] = events.assign(
            replication=replication, variant=variant.name
        )
    return frames
