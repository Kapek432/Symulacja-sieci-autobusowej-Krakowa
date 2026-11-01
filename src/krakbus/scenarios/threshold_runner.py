"""Atomowy skan M5: sparowane komórki, CRN i zdarzenia próby kontrolnej."""

import argparse
import logging
import time
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT
from krakbus.scenarios.interventions import apply_variant
from krakbus.scenarios.protocol import SegmentShock, Variant, replication_seeds
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs
from krakbus.scenarios.threshold_metrics import chronology_audit, measure_effect
from krakbus.sim.boundary import boundary_starts
from krakbus.sim.fast import run_fast
from krakbus.sim.model import trip_l_min
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)


def simulate_grid(net, cfg, noise, ends, routes, source, raw, *, save_events):
    """Liczy siatkę jednej sparowanej replikacji bez ponownego losowania.

    Args:
        net: Pełna sieć dnia z niezmienną kolejnością wierszy.
        cfg: Zamrożona konfiguracja gamma=0 wariantu historycznego.
        noise: Jeden bazowy szum zgodny z pełną siecią.
        ends: Bankowe końce poprzedników poza zakresem [s].
        routes: Linie zakresu, aktywne w danym dniu.
        source: Słownik odcinka from_stop/to_stop i linii kotwiczącej.
        raw: Projekt siatki, progów i horyzontów.
        save_events: Czy utrwalić wszystkie zdarzenia tej replikacji.

    Returns:
        Metryki kontrastów shock/reserve/total, diagnostyka i zdarzenia albo
        pusta ramka. Kontrast shock używa referencji przy tym samym zapasie.
    """
    selected = select_trips(net, routes)
    shock = SegmentShock(source["from_stop"], source["to_stop"], *raw["window_s"], 0)
    exposed = shock_exposure(net, (shock,))
    roots = set(exposed.loc[exposed.route_id.astype(str).isin(routes), "trip_id"])
    if not roots:
        raise ValueError("brak ekspozycji źródła w zakresie")
    thresholds = sorted({raw["affected_threshold_s"], *raw["sensitivity_thresholds_s"]})
    references = {}
    targets = {}
    for factor in raw["layover_factors"]:
        target, _, reserves = apply_variant(
            net, cfg, Variant("reserve", factor), routes
        )
        starts = boundary_starts(target, selected, noise, cfg.model, ends)
        references[factor] = run_fast(target, selected, noise, cfg.model, starts)
        targets[factor] = (target, starts, reserves)
    metrics, diagnostics, events = [], [], []
    for factor in raw["layover_factors"]:
        target, starts, reserves = targets[factor]
        for amplitude in raw["shock_delays_s"]:
            cell = f"m{factor:g}-a{amplitude:g}"
            current_noise = apply_shocks(
                noise, net, cfg.model, (replace(shock, delay_s=amplitude),)
            )
            delay = (
                references[factor]
                if amplitude == 0
                else run_fast(target, selected, current_noise, cfg.model, starts)
            )
            for contrast, reference in [
                ("shock", references[factor]),
                ("total", references[1]),
            ]:
                table = measure_effect(
                    net,
                    selected,
                    delay,
                    reference,
                    roots,
                    thresholds,
                    raw["metric_horizon_s"],
                    require_nonnegative=contrast == "shock",
                )
                metrics.append(
                    table.assign(
                        factor=factor, amplitude_s=amplitude, contrast=contrast
                    )
                )
            if amplitude == 0:
                table = measure_effect(
                    net,
                    selected,
                    delay,
                    references[1],
                    roots,
                    thresholds,
                    raw["metric_horizon_s"],
                    require_nonnegative=False,
                )
                metrics.append(
                    table.assign(
                        factor=factor, amplitude_s=amplitude, contrast="reserve"
                    )
                )
            diagnostic = chronology_audit(net, selected, delay)
            eligible = reserves.loc[reserves.eligible]
            minima = pd.Series(trip_l_min(net, cfg.model), index=net.trips.index)
            margins = eligible.effective_reserve_s - eligible.trip_id.map(minima)
            diagnostic.update(
                cell=cell,
                factor=factor,
                amplitude_s=amplitude,
                direct_courses=len(roots),
                reserve_below_min_fraction=float(margins.lt(0).mean())
                if len(margins)
                else np.nan,
                reserve_margin_median_s=float(margins.median())
                if len(margins)
                else np.nan,
            )
            diagnostics.append(diagnostic)
            if save_events:
                events.append(
                    to_events(net, selected, delay, cell, 0).assign(cell=cell)
                )
    # Tożsamość z przejściem przez kod transformacji, a nie kopią tablicy referencji.
    target, starts, _ = targets[1]
    identity = run_fast(
        target,
        selected,
        apply_shocks(noise, net, cfg.model, (shock,)),
        cfg.model,
        starts,
    )
    if not np.array_equal(identity, references[1], equal_nan=True):
        raise ValueError("niezgodna kontrola identity")
    diagnostics.append(
        {
            **chronology_audit(net, selected, identity),
            "cell": "identity",
            "factor": 1.0,
            "amplitude_s": 0.0,
            "direct_courses": len(roots),
        }
    )
    if save_events:
        events.append(
            to_events(net, selected, identity, "identity", 0).assign(cell="identity")
        )
    return (
        pd.concat(metrics, ignore_index=True),
        pd.DataFrame(diagnostics),
        pd.concat(events, ignore_index=True) if events else pd.DataFrame(),
    )


def run_grid(raw, design, output, *, resume=False, audit_only=False):
    """Archiwizuje wejścia i wykonuje atomowe siatki dnia/replikacji.

    Args:
        raw: Zwalidowany projekt; smoke wymaga osobnego YAML i katalogu.
        design: Ścieżka YAML utrwalana z SHA.
        output: Nowy katalog uruchomienia albo zgodny katalog do wznowienia.
        resume: Czy sprawdzić tożsamość i pominąć ukończone partycje.
        audit_only: Czy wyłącznie zweryfikować model i ekspozycje bez zapisu run.

    Returns:
        Lista rekordów ekspozycji dnia/zakresu/źródła, także dla samego audytu.

    Raises:
        ValueError: Zmienione wejścia, brak ekspozycji lub uszkodzone wznowienie.
    """
    started = time.monotonic()
    design_sha = sha256(design)
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    cfg = replace(cfg, boundary="observed")
    scope_routes, exposures = {}, []
    tables = {"boundary.parquet": inputs.boundary.table}
    for day in raw["days"]:
        net = inputs.networks[day]
        active = sorted(net.trips.route_id.astype(str).unique())
        for scope in raw["scopes"]:
            routes = (
                active
                if scope == "city_active_per_day"
                else sorted(set(active) & set(accepted))
            )
            scope_routes[scope, day] = routes
            for source in raw["sources"]:
                shock = SegmentShock(
                    source["from_stop"], source["to_stop"], *raw["window_s"], 0
                )
                ex = shock_exposure(net, (shock,))
                ex = ex.loc[ex.route_id.astype(str).isin(routes)].copy()
                if ex.empty:
                    raise ValueError("brak ekspozycji źródła")
                ex["model_origin"] = ex.route_id.astype(str).map(origins)
                key = f"exposure/{scope}/{day}/{source['anchor_route']}.parquet"
                tables[key] = ex
                exposures.append(
                    {
                        "scope": scope,
                        "service_date": day,
                        "source": source["anchor_route"],
                        "courses": len(
                            net.trips.loc[net.trips.route_id.astype(str).isin(routes)]
                        ),
                        "routes": len(routes),
                        "direct_courses": ex.trip_id.nunique(),
                        "direct_lines": ex.route_id.nunique(),
                    }
                )
        for name, table in [
            ("trips", net.trips.reset_index()),
            ("stop_times", net.stop_times),
            ("segments", net.segments.reset_index()),
        ]:
            tables[f"network/{day}/{name}.parquet"] = table
    if audit_only:
        LOG.info("audyt OK: %s", exposures)
        return exposures
    sources = {"design.yaml": Path(design)}
    expected = {"design.yaml": design_sha}
    for kind in ["training", "evaluation", "registry"]:
        spec = raw["model"][kind]
        sources[f"{kind}-origin.json"] = ROOT / spec["path"] / "snapshot.json"
        expected[f"{kind}-origin.json"] = spec["sha256"]
    registry_root = ROOT / raw["model"]["registry"]["path"]
    from krakbus.calib.snapshot import verify_snapshot

    for name, checksum in verify_snapshot(registry_root)["files"].items():
        sources[f"models/{name}"] = registry_root / name
        expected[f"models/{name}"] = checksum
    tables["exposure-summary.parquet"] = pd.DataFrame(exposures)
    tables["model-origins.parquet"] = pd.DataFrame(
        [{"route_id": r, "model_origin": o} for r, o in origins.items()]
    )
    identity = {
        "protocol": raw,
        "inputs": inputs.fingerprints,
        "sources": expected,
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ["numpy", "pandas", "pyarrow", "simpy", "PyYAML"]
        },
        "scope_routes": {
            f"{scope}:{day}": r for (scope, day), r in scope_routes.items()
        },
    }
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        write_partition(
            output, "inputs", tables, sources=sources, expected_sources=expected
        )
    seeds = replication_seeds(raw["base_seed"], raw["replications"])
    for day in raw["days"]:
        net = inputs.networks[day]
        for replication, seed in enumerate(seeds):
            day_seed = CalibrationContext.day_seed(seed, day)
            noise = draw_noise(net, cfg.model, day_seed)
            for scope in raw["scopes"]:
                routes = scope_routes[scope, day]
                ends = inputs.boundary.draw(net, routes, day_seed)
                for source in raw["sources"]:
                    key = f"{scope}-{source['anchor_route']}-{day}-{replication:04d}"
                    if completed_partition(output, key):
                        continue
                    begin = time.monotonic()
                    metrics, diag, events = simulate_grid(
                        net,
                        cfg,
                        noise,
                        ends,
                        routes,
                        source,
                        raw,
                        save_events=replication in raw["full_events_replications"],
                    )
                    labels = {
                        "scope": scope,
                        "source": source["anchor_route"],
                        "service_date": day,
                        "replication": replication,
                        "seed": day_seed,
                    }
                    result = {
                        "metrics.parquet": metrics.assign(**labels),
                        "chronology.parquet": diag.assign(**labels),
                    }
                    if len(events):
                        result["events.parquet"] = events.assign(**labels)
                    result["timing.parquet"] = pd.DataFrame(
                        [{"elapsed_before_write_s": time.monotonic() - begin}]
                    )
                    write_partition(output, key, result)
                    LOG.info("ukończono %s", key)
    LOG.info("run zakończony w %.2f s", time.monotonic() - started)
    return exposures


def main():
    """Obsługuje audyt, uruchomienie, metryki i raport dedykowanej siatki #33."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--stage", choices=["audit", "run", "report", "all"], default="audit"
    )
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    raw = load_design(args.design)
    if args.stage in {"audit", "run", "all"}:
        run_grid(
            raw,
            args.design,
            args.output,
            resume=args.resume,
            audit_only=args.stage == "audit",
        )
    if args.stage in {"report", "all"}:
        from krakbus.scenarios.threshold_report import write_report

        write_report(args.output, raw)


if __name__ == "__main__":
    main()
