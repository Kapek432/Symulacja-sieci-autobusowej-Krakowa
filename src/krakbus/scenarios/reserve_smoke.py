"""Sparowana diagnostyka C2: fizyczny rozkład, ekspozycja i chronologia szoku."""

import argparse
import logging
from dataclasses import replace
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.protocol import SegmentShock, replication_seeds
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs
from krakbus.scenarios.threshold_metrics import chronology_audit, measure_effect
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments, trip_l_min
from krakbus.sim.network import chain_order, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)


def paired_smoke(
    net, variants, model, noise, ends, routes, source, raw, *, save_events=False
):
    """Porównuje osiem rzeczywistych planów z własnymi kontrolami bez szoku.

    Args:
        net: Oryginalna pełna sieć wyznaczająca kohortę metryk i kolejność kluczy.
        variants: Mnożnik -> nowa sieć C2, z identyczną kolejnością zdarzeń.
        model: Model gamma=0 z dodatnim min_travel_s i zamrożonymi parametrami.
        noise: Jeden szum pełnej sieci obejmujący maksymalny horyzont wariantów.
        ends: Bankowe końcowe opóźnienia poprzedników poza zakresem [s].
        routes: Linie zakresu aktywne w danym dniu.
        source: Kotwica i para from_stop/to_stop odcinka szoku.
        raw: Historyczny projekt określający okna [s] i progi przyrostu [s].
        save_events: Czy zapisać pełne zdarzenia wyłącznie m=1, A=0/300.

    Returns:
        Słownik tabel metryk, kontroli chronologii i ekspozycji. Kontrasty shock
        są względem własnego baseline; clock zawierają także przesunięcie planu.
        Brak ekspozycji daje zero efektu szoku, nie błąd.

    Raises:
        ValueError: Niekompletne losowania, różne klucze planów lub ujemny efekt.
        AssertionError: Naruszenie fizycznej chronologii, brzegów albo parowania.
    """
    selected = select_trips(net, routes)
    first = net.trips.row_start.to_numpy(int)
    last = first + net.trips.n_rows.to_numpy(int) - 1
    trip_rows = np.repeat(np.arange(len(net.trips)), net.trips.n_rows.to_numpy(int))
    active = np.isin(trip_rows, selected)
    segment_rows = np.concatenate([np.arange(first[p], last[p]) for p in selected])
    thresholds = sorted({raw["affected_threshold_s"], *raw["sensitivity_thresholds_s"]})
    shock = SegmentShock(source["from_stop"], source["to_stop"], *raw["window_s"], 300)
    minima = trip_l_min(net, model)
    starts, references, exposures = {}, {}, {}
    for factor, target in variants.items():
        if not target.trips.index.equals(net.trips.index) or not target.stop_times[
            ["trip_id", "stop_sequence"]
        ].equals(net.stop_times[["trip_id", "stop_sequence"]]):
            raise ValueError("C2 wymaga identycznej kolejności kluczy")
        required = int(target.stop_times.dep_s.max() // model.u.window_s) + 1
        if noise.u.shape[1] < required:
            raise ValueError("pole u nie obejmuje wszystkich wariantów")
        starts[factor] = chronological_boundary(target, selected, noise, model, ends)
        references[factor] = run_chronological(
            target, selected, noise, model, starts[factor]
        )
        exposure = shock_exposure(target, (shock,))
        exposures[factor] = exposure.loc[
            exposure.route_id.astype(str).isin(routes)
        ].copy()
    control_exposure = set(
        map(tuple, exposures[1][["trip_id", "stop_sequence"]].to_numpy())
    )
    control_shift = (
        variants[1].stop_times.arr_s.to_numpy() - net.stop_times.arr_s.to_numpy()
    )
    control_clock = references[1] + control_shift
    metrics, audits, exposure_tables, events = [], [], [], []
    order = chain_order(net, selected)
    linked = order.loc[order.prev_sel.ge(0)]
    p, q = linked.trip.to_numpy(int), linked.prev_sel.to_numpy(int)
    eligible = net.stop_times.arr_s.ge(
        raw["metric_horizon_s"][0]
    ) & net.stop_times.arr_s.lt(raw["metric_horizon_s"][1])
    cohort = set(net.stop_times.loc[eligible, "trip_id"]) & set(
        net.trips.iloc[selected].index
    )
    for factor, target in variants.items():
        exposed = exposures[factor]
        roots = set(exposed.trip_id)
        reachable = descendants(target.trips.iloc[selected], roots)
        outside = active & ~net.stop_times.trip_id.isin(reachable).to_numpy()
        keys = set(map(tuple, exposed[["trip_id", "stop_sequence"]].to_numpy()))
        exposure_tables.append(exposed.assign(factor=factor))
        shift = target.stop_times.arr_s.to_numpy() - net.stop_times.arr_s.to_numpy()
        original_increment = base_increments(target, noise, model)
        hit = pd.MultiIndex.from_frame(
            target.stop_times[["trip_id", "stop_sequence"]]
        ).isin(pd.MultiIndex.from_frame(exposed[["trip_id", "stop_sequence"]]))
        for amplitude in [0, 300]:
            changed = apply_shocks(
                noise, target, model, (replace(shock, delay_s=amplitude),)
            )
            injection = base_increments(target, changed, model) - original_increment
            np.testing.assert_allclose(
                injection[active], amplitude * hit[active], atol=1e-6, rtol=0
            )
            # A=0 również przechodzi przez transformację pola i kernel.
            delay = run_chronological(target, selected, changed, model, starts[factor])
            if amplitude == 0:
                assert np.array_equal(delay, references[factor], equal_nan=True)
            effect = delay - references[factor]
            assert np.allclose(effect[outside], 0, atol=1e-6, rtol=0)
            assert np.all(effect[active] >= -1e-6)
            diag = chronology_audit(target, selected, delay)
            assert diag["negative_travel_count"] == diag["overlapping_trips"] == 0
            actual_arr = target.stop_times.arr_s.to_numpy() + delay
            actual_dep = target.stop_times.dep_s.to_numpy() + delay
            duration = actual_arr[segment_rows + 1] - actual_dep[segment_rows]
            assert np.isfinite(delay[active]).all() and np.all(
                duration >= model.min_travel_s - 1e-6
            )
            margin = actual_dep[first[p]] - actual_arr[last[q]] - minima[p]
            assert np.all(margin >= -1e-6)
            # Ucięty poprzednik jest dostępny według jego nowego planu i bankowej reszty.
            boundary_checked = 0
            if ends is not None:
                for child in starts[factor]:
                    parent = target.trips.prev_trip.iloc[child]
                    if parent in ends and np.isfinite(ends[parent]):
                        available = target.trips.loc[parent, "end_s"] + ends[parent]
                        assert actual_arr[first[child]] >= available - 1e-6
                        assert (
                            actual_dep[first[child]] >= available + minima[child] - 1e-6
                        )
                        boundary_checked += 1
            for contrast, value, reference in [
                ("shock", delay, references[factor]),
                ("total_clock", delay + shift, control_clock),
            ]:
                metrics.append(
                    measure_effect(
                        net,
                        selected,
                        value,
                        reference,
                        roots,
                        thresholds,
                        raw["metric_horizon_s"],
                        require_nonnegative=contrast == "shock",
                    ).assign(factor=factor, amplitude_s=amplitude, contrast=contrast)
                )
            if amplitude == 0:
                metrics.append(
                    measure_effect(
                        net,
                        selected,
                        delay + shift,
                        control_clock,
                        roots,
                        thresholds,
                        raw["metric_horizon_s"],
                        require_nonnegative=False,
                    ).assign(
                        factor=factor, amplitude_s=amplitude, contrast="reserve_clock"
                    )
                )
            audits.append(
                diag
                | {
                    "factor": factor,
                    "amplitude_s": amplitude,
                    "exposed_events": len(exposed),
                    "direct_courses": len(roots),
                    "direct_courses_in_cohort": len(roots & cohort),
                    "nominal_dose_s": amplitude * len(exposed),
                    "exposure_in": len(keys - control_exposure),
                    "exposure_out": len(control_exposure - keys),
                    "minimum_turnaround_violations": int((margin < -1e-6).sum()),
                    "boundary_checked": boundary_checked,
                    "outside_graph_max_abs_s": float(abs(effect[outside]).max())
                    if outside.any()
                    else 0.0,
                    "minimum_actual_travel_s": float(duration.min()),
                    "u_windows": noise.u.shape[1],
                }
            )
            if save_events and factor == 1:
                events.append(
                    to_events(target, selected, delay, f"C2-m1-a{amplitude}", 0).assign(
                        factor=factor, amplitude_s=amplitude
                    )
                )
    tables = {
        "metrics.parquet": pd.concat(metrics, ignore_index=True),
        "chronology.parquet": pd.DataFrame(audits),
        "exposure.parquet": pd.concat(exposure_tables, ignore_index=True),
    }
    if events:
        tables["events.parquet"] = pd.concat(events, ignore_index=True)
    return tables


def run_smoke(design: Path, output: Path, *, resume=False):
    """Uruchamia C2 N=1 z trzema dniami i źródłami oraz pełnym audytem par.

    Args:
        design: Historyczny YAML z zamrożonymi wejściami, mnożnikami i źródłami.
        output: Nowy katalog C2 smoke, odrębny od audytu planów i historii.
        resume: Czy zweryfikować tożsamość i ominąć ukończone partycje.

    Returns:
        Katalog niezmiennych wyników i wejść z SHA oraz wspólnymi seedami.

    Raises:
        ValueError: Zmieniona tożsamość źródeł, kodu lub niekompletny projekt.
        AssertionError: Naruszenie warunków sparowanej diagnostyki.
    """
    raw = load_design(design)
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    model = replace(cfg.model, min_travel_s=1.0)
    protocol = ROOT / "docs/experiments/REZERWA_PROBA_TECHNICZNA.md"
    plan_protocol = ROOT / "docs/experiments/REZERWA_PLAN_ODJAZDOW.md"
    seed = replication_seeds(raw["base_seed"], 30)[0]
    sources = {
        "design.yaml": design,
        "protocol.md": protocol,
        "plan-protocol.md": plan_protocol,
    }
    expected = {name: sha256(path) for name, path in sources.items()}
    for kind in ["training", "evaluation", "registry"]:
        spec = raw["model"][kind]
        sources[f"{kind}-origin.json"] = ROOT / spec["path"] / "snapshot.json"
        expected[f"{kind}-origin.json"] = spec["sha256"]
    registry = ROOT / raw["model"]["registry"]["path"]
    for name, h in verify_snapshot(registry)["files"].items():
        sources[f"models/{name}"] = registry / name
        expected[f"models/{name}"] = h
    identity = {
        "revision": "C2-paired-smoke-v1",
        "source_design": raw,
        "sources": expected,
        "replications": 1,
        "seed_from_n30": seed,
        "amplitudes_s": [0, 300],
        "min_travel_s": 1.0,
        "inputs": inputs.fingerprints,
        "origins": origins,
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name) for name in ["numpy", "pandas", "pyarrow", "PyYAML"]
        },
    }
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        tables = {"boundary.parquet": inputs.boundary.table}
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
        variants = {
            m: materialize_reserve(net, model, m)[0] for m in raw["layover_factors"]
        }
        longest = max(variants.values(), key=lambda v: v.stop_times.dep_s.max())
        day_seed = CalibrationContext.day_seed(seed, day)
        noise = draw_noise(longest, model, day_seed)
        for scope in raw["scopes"]:
            active = set(net.trips.route_id.astype(str))
            routes = sorted(
                active if scope == "city_active_per_day" else active & set(accepted)
            )
            ends = inputs.boundary.draw(net, routes, day_seed)
            for source in raw["sources"]:
                key = f"{scope}-{source['anchor_route']}-{day}-0000"
                if completed_partition(output, key):
                    continue
                tables = paired_smoke(
                    net,
                    variants,
                    model,
                    noise,
                    ends,
                    routes,
                    source,
                    raw,
                    save_events=day == raw["days"][0] and source == raw["sources"][0],
                )
                labels = {
                    "scope": scope,
                    "source": source["anchor_route"],
                    "service_date": day,
                    "replication": 0,
                    "seed": day_seed,
                }
                write_partition(
                    output,
                    key,
                    {name: frame.assign(**labels) for name, frame in tables.items()},
                )
                LOG.info("C2 smoke ukończono %s", key)
    return output


def main():
    """Uruchamia wyłącznie diagnostyczny smoke C2, bez automatycznego N=30."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    run_smoke(args.design, args.output, resume=args.resume)


if __name__ == "__main__":
    main()
