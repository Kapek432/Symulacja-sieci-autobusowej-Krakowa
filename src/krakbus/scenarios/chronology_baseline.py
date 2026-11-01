"""Ocena fizycznego baseline sieci bez skanu zapasu i bez refitu parametrów."""

import argparse
import logging
import time
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.protocol import replication_seeds
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs
from krakbus.scenarios.threshold_metrics import chronology_audit
from krakbus.sim.boundary import boundary_starts
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.fast import run_fast
from krakbus.sim.model import base_increments, trip_l_min
from krakbus.sim.network import chain_order, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.operational import run_operational
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)


def compare_routes(net, selected, legacy, chronological, observed, origins):
    """Porównuje rozkłady na wspólnych kluczach dobrych przyjazdów dnia.

    Args:
        net: Pełna sieć z planowym oknem porównania [s].
        selected: Pozycje kursów symulowanego zakresu.
        legacy: Opóźnienia historyczne w kolejności stop_times [s].
        chronological: Opóźnienia nowego baseline [s] w tej samej kolejności.
        observed: Kanoniczne obserwacje wejść M4, z datą i dobrym arr_delay_s.
        origins: Linia -> jawne źródło parametrów route lub group:nazwa.

    Returns:
        Linia, pochodzenie i mediana/p90 opóźnienia [s] trzech źródeł oraz
        liczebność wspólnego wsparcia i planowych wizyt. Miary poniżej 30
        wspólnych przyjazdów pozostają NaN, bez filtrowania linii.
    """
    st = net.stop_times.copy()
    st["legacy"] = legacy
    st["chronological"] = chronological
    st["route_id"] = st.trip_id.map(net.trips.route_id).astype(str)
    routes = set(net.trips.iloc[selected].route_id.astype(str))
    st = st.loc[st.route_id.isin(routes) & st.arr_s.ge(18000) & st.arr_s.lt(82800)]
    obs = observed.loc[
        observed.service_date.eq(net.service_date),
        ["trip_id", "stop_sequence", "arr_delay_s"],
    ]
    joined = st.merge(
        obs, on=["trip_id", "stop_sequence"], how="left", validate="one_to_one"
    )
    rows = []
    for route in sorted(routes):
        frame = joined.loc[joined.route_id.eq(route)]
        support = frame.loc[np.isfinite(frame.arr_delay_s.to_numpy(dtype=float))]
        row = {
            "route_id": route,
            "model_origin": origins[route],
            "n": len(support),
            "n_planned": len(frame),
            "coverage": len(support) / len(frame) if len(frame) else np.nan,
        }
        for name, column in [
            ("observed", "arr_delay_s"),
            ("legacy", "legacy"),
            ("chronological", "chronological"),
        ]:
            for label, q in [("median", 0.5), ("p90", 0.9)]:
                row[f"{name}_{label}_s"] = (
                    support[column].quantile(q) if len(support) >= 30 else np.nan
                )
        rows.append(row)
    return pd.DataFrame(rows)


def assess_baseline(design, output, *, resume=False):
    """Wykonuje rewizję C1: trzy replikacje i dwa konteksty baseline.

    Args:
        design: Historyczny projekt z literałami SHA, dniami i zakresami.
        output: Nowy katalog C1, odrębny od poprzednich wyników.
        resume: Czy wznowić dokładnie ten sam kod, model i projekt.

    Returns:
        Katalog wyników, zawierający również odrębny wynik porównania operational.

    Raises:
        ValueError: Niepoprawny wariant, chronologia albo tożsamość wznowienia.
        AssertionError: Niezgodność kernela z operational lub fizyczne naruszenie.
    """
    started = time.monotonic()
    raw = load_design(design)
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    model = replace(cfg.model, min_travel_s=1.0)
    seeds = list(replication_seeds(raw["base_seed"], 30)[:3])
    identity = {
        "revision": "C1-baseline-only",
        "source_design": raw,
        "source_design_sha": sha256(design),
        "new_min_travel_s": 1.0,
        "gamma": 0.0,
        "seeds": seeds,
        "replications": 3,
        "inputs": inputs.fingerprints,
        "origins": origins,
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ["numpy", "pandas", "pyarrow", "simpy", "PyYAML"]
        },
    }
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        sources = {"design.yaml": Path(design)}
        expected = {"design.yaml": sha256(design)}
        for kind in ["training", "evaluation", "registry"]:
            spec = raw["model"][kind]
            sources[f"{kind}-origin.json"] = ROOT / spec["path"] / "snapshot.json"
            expected[f"{kind}-origin.json"] = spec["sha256"]
        registry = ROOT / raw["model"]["registry"]["path"]
        for name, h in verify_snapshot(registry)["files"].items():
            sources[f"models/{name}"] = registry / name
            expected[f"models/{name}"] = h
        tables = {
            "boundary.parquet": inputs.boundary.table,
            "model-origins.parquet": pd.DataFrame(
                [{"route_id": r, "model_origin": o} for r, o in origins.items()]
            ),
        }
        for day in raw["days"]:
            net = inputs.networks[day]
            for name, frame in [
                ("trips", net.trips.reset_index()),
                ("stop_times", net.stop_times),
                ("segments", net.segments.reset_index()),
            ]:
                tables[f"network/{day}/{name}.parquet"] = frame
        write_partition(
            output, "inputs", tables, sources=sources, expected_sources=expected
        )
    for day in raw["days"]:
        net = inputs.networks[day]
        for rep, seed in enumerate(seeds):
            seed = CalibrationContext.day_seed(seed, day)
            # Minimum czasu jazdy nie zmienia rozkładów losowych ani ich kolejności.
            noise = draw_noise(net, cfg.model, seed)
            for scope in raw["scopes"]:
                key = f"{scope}-{day}-{rep:04d}"
                if completed_partition(output, key):
                    continue
                active = sorted(net.trips.route_id.astype(str).unique())
                routes = (
                    active
                    if scope == "city_active_per_day"
                    else sorted(set(active) & set(accepted))
                )
                selected = select_trips(net, routes)
                ends = inputs.boundary.draw(net, routes, seed)
                old_starts = boundary_starts(net, selected, noise, cfg.model, ends)
                new_starts = chronological_boundary(net, selected, noise, model, ends)
                old = run_fast(net, selected, noise, cfg.model, old_starts)
                new = run_chronological(net, selected, noise, model, new_starts)
                audit = []
                for context, delay in [("legacy", old), ("chronological", new)]:
                    audit.append(
                        chronology_audit(net, selected, delay) | {"context": context}
                    )
                assert (
                    audit[1]["negative_travel_count"] == 0
                    and audit[1]["overlapping_trips"] == 0
                ), audit[1]
                order = chain_order(net, selected)
                linked = order.loc[order.prev_sel.ge(0)]
                starts = net.trips.row_start.to_numpy(int)
                last = starts + net.trips.n_rows.to_numpy(int) - 1
                arr = net.stop_times.arr_s.to_numpy() + new
                dep = net.stop_times.dep_s.to_numpy() + new
                p = linked.trip.to_numpy(int)
                q = linked.prev_sel.to_numpy(int)
                margin = dep[starts[p]] - arr[last[q]] - trip_l_min(net, model)[p]
                assert np.all(margin >= -1e-6)
                audit[1]["minimum_turnaround_violations"] = int((margin < -1e-6).sum())
                rows = np.concatenate([np.arange(starts[p], last[p]) for p in selected])
                durations = (
                    net.stop_times.t_s.to_numpy()[rows] + new[rows + 1] - new[rows]
                )
                assert np.all(durations >= 1 - 1e-6)
                inc = base_increments(net, noise, cfg.model)
                audit[1]["floor_active_count"] = int(
                    (net.stop_times.t_s.to_numpy()[rows] + inc[rows] < 1).sum()
                )
                common = np.isfinite(new) & np.isfinite(old)
                audit[1]["mean_delay_change_s"] = float(
                    (new[common] - old[common]).mean()
                )
                if (
                    day == raw["days"][0]
                    and rep == 0
                    and scope == "city_active_per_day"
                ):
                    reference = run_operational(net, selected, noise, model, new_starts)
                    np.testing.assert_allclose(
                        new, reference.arr_delay_s, atol=1e-6, rtol=0, equal_nan=True
                    )
                    audit[1]["operational_max_abs_difference_s"] = float(
                        np.nanmax(abs(new - reference.arr_delay_s))
                    )
                labels = {
                    "service_date": day,
                    "replication": rep,
                    "seed": seed,
                    "scope": scope,
                }
                tables = {
                    "audit.parquet": pd.DataFrame(audit).assign(**labels),
                    "route-comparison.parquet": compare_routes(
                        net, selected, old, new, inputs.observed, origins
                    ).assign(**labels),
                }
                if rep == 0:
                    events = []
                    for context, delay in [("legacy", old), ("chronological", new)]:
                        events.append(
                            to_events(
                                net, selected, delay, f"C1-{context}", seed
                            ).assign(context=context, **labels)
                        )
                    tables["events.parquet"] = pd.concat(events, ignore_index=True)
                write_partition(output, key, tables)
                LOG.info("ukończono %s", key)
    LOG.info("C1 zakończony w %.2f s", time.monotonic() - started)
    return output


def main():
    """Uruchamia odrębną ocenę C1 i zachowuje historyczny projekt bez zmian."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    assess_baseline(args.design, args.output, resume=args.resume)


if __name__ == "__main__":
    main()
