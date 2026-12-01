"""Pełne N=30 C4 z bramką zgodności z zapisanym C3 i atomowym wznowieniem."""

import argparse
import json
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
from krakbus.scenarios.fixed_grid import grid_audit, grid_delays, grid_metrics
from krakbus.scenarios.protocol import SegmentShock, replication_seeds
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.shock_metrics import descendants
from krakbus.scenarios.shocks import shock_exposure
from krakbus.scenarios.threshold_inputs import (
    load_design,
    prepare_inputs,
    scenario_reference,
    scope_routes,
)
from krakbus.sim.model import base_increments
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)
C3_SHA = "cb64620f4f4b15c153d8eb35fdc8ed4c534105712a9c6652f640b81dd61cfd0e"


def run_full(design: Path, output: Path, *, resume=False, gate_only=False):
    """Wykonuje pełną siatkę C4 po zgodności pierwszych trzech replikacji z C3.

    Args:
        design: YAML z N=30 i pełną siatką A=0/60/120/300/600 s; nowa wersja
            przypina referencję skalarną przez references.c3.
        output: Nowy katalog C4, różny od C3 i poprzednich smoke.
        resume: Czy sprawdzić tożsamość i ominąć ukończone partycje.
        gate_only: Czy zakończyć po zgodności pierwszych trzech replikacji z C3.

    Returns:
        Katalog wejść, wymuszeń i wyników. gate.json potwierdza bramkę przed
        pozostałymi replikacjami; nie oznacza kompletnego N=30.

    Raises:
        ValueError: Niepełny projekt, zmieniona referencja lub tożsamość wznowienia.
        AssertionError: Niezgodność z C3, błędne komórki lub chronologia.
    """
    began = time.monotonic()
    raw = load_design(design)
    if raw["replications"] != 30 or raw["shock_delays_s"] != [0, 60, 120, 300, 600]:
        raise ValueError("C4 wymaga zamrożonej pełnej siatki N=30")
    previous, reference_sha = scenario_reference(
        raw, "c3", ROOT / "data/processed/scenarios/m5-fixed-source-c3-v1", C3_SHA
    )
    old = json.loads((previous / "run.json").read_text())["identity"]
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    if inputs.fingerprints != old["inputs"] or {
        k: v for k, v in raw.items() if k != "references"
    } != {k: v for k, v in old["source_design"].items() if k != "references"}:
        raise ValueError("wejścia C4 różne od referencji C3")
    model = replace(cfg.model, min_travel_s=1.0)
    protocol = ROOT / "docs/experiments/REZERWA_SKAN_ZAKLOCEN.md"
    source_part = previous / "partitions/inputs"
    source_record = verify_snapshot(source_part)
    sources = {name: source_part / name for name in source_record["files"]}
    expected = dict(source_record["files"])
    sources.update({"full-protocol.md": protocol, "c3-run.json": previous / "run.json"})
    expected.update(
        {"full-protocol.md": sha256(protocol), "c3-run.json": reference_sha}
    )
    identity = {
        "revision": "C4-full-fixed-grid-v1",
        "protocol": raw,
        "sources": expected,
        "inputs": inputs.fingerprints,
        "origins": origins,
        "seeds": list(replication_seeds(raw["base_seed"], 30)),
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
        write_partition(
            output, "inputs", {}, sources=sources, expected_sources=expected
        )
    all_variants = {}
    all_keys = {}
    all_hits = {}
    for day in raw["days"]:
        net = inputs.networks[day]
        variants = {
            m: materialize_reserve(net, model, m)[0] for m in raw["layover_factors"]
        }
        all_variants[day] = variants
        for source in raw["sources"]:
            anchor = source["anchor_route"]
            keys = shock_exposure(
                variants[1],
                (
                    SegmentShock(
                        source["from_stop"], source["to_stop"], *raw["window_s"], 300
                    ),
                ),
            )
            all_keys[day, anchor] = keys
            all_hits[day, anchor] = pd.MultiIndex.from_frame(
                net.stop_times[["trip_id", "stop_sequence"]]
            ).isin(pd.MultiIndex.from_frame(keys[["trip_id", "stop_sequence"]]))
    # Pełne pozostałe N startuje dopiero po wszystkich 54 zgodnościach C3.
    for stage, reps in [("gate", range(3)), ("full", range(3, 30))]:
        if stage == "full" and gate_only:
            break
        for day in raw["days"]:
            net = inputs.networks[day]
            variants = all_variants[day]
            longest = max(variants.values(), key=lambda n: n.stop_times.dep_s.max())
            for rep in reps:
                wanted = [
                    f"{scope}-{s['anchor_route']}-{day}-{rep:04d}"
                    for scope in raw["scopes"]
                    for s in raw["sources"]
                ]
                if all(completed_partition(output, k) for k in wanted):
                    continue
                day_seed = CalibrationContext.day_seed(identity["seeds"][rep], day)
                noise = draw_noise(longest, model, day_seed)
                increments = base_increments(variants[1], noise, model)
                forcing_key = f"forcing-{day}-{rep:04d}"
                if not completed_partition(output, forcing_key):
                    write_partition(
                        output,
                        forcing_key,
                        {
                            "increments.parquet": pd.DataFrame(
                                {"increment_s": increments}
                            ),
                            "delta.parquet": pd.DataFrame(
                                {"trip_id": net.trips.index, "delta_s": noise.delta}
                            ),
                        },
                    )
                for scope in raw["scopes"]:
                    active = set(net.trips.route_id.astype(str))
                    routes = scope_routes(raw, scope, active, accepted)
                    selected = select_trips(net, routes)
                    ends = inputs.boundary.draw(net, routes, day_seed)
                    for source in raw["sources"]:
                        anchor = source["anchor_route"]
                        key = f"{scope}-{anchor}-{day}-{rep:04d}"
                        if completed_partition(output, key):
                            continue
                        start = time.monotonic()
                        keys = all_keys[day, anchor]
                        exposure = keys.loc[
                            keys.route_id.astype(str).isin(routes)
                        ].copy()
                        roots = set(exposure.trip_id)
                        delays, dose = grid_delays(
                            net,
                            variants,
                            selected,
                            increments,
                            noise.delta,
                            ends,
                            model,
                            all_hits[day, anchor],
                            raw["shock_delays_s"],
                        )
                        metrics = grid_metrics(net, selected, delays, roots, raw)
                        audit = grid_audit(
                            net, variants, selected, delays, roots, model, ends
                        )
                        audit["factor"] = audit.m_index.map(
                            dict(enumerate(raw["layover_factors"]))
                        )
                        audit["amplitude_s"] = audit.a_index.map(
                            dict(enumerate(raw["shock_delays_s"]))
                        )
                        audit["nominal_dose_s"] = audit.amplitude_s * len(exposure)
                        audit["effective_dose_s"] = audit.a_index.map(
                            dict(enumerate(dose))
                        )
                        audit["direct_courses"] = len(roots)
                        exposure["model_origin"] = exposure.route_id.astype(str).map(
                            origins
                        )
                        results = {
                            "metrics.parquet": metrics,
                            "chronology.parquet": audit,
                            "exposure.parquet": exposure,
                        }
                        eligible = set(
                            net.stop_times.loc[
                                net.stop_times.arr_s.ge(raw["metric_horizon_s"][0])
                                & net.stop_times.arr_s.lt(raw["metric_horizon_s"][1]),
                                "trip_id",
                            ]
                        ) & set(net.trips.iloc[selected].index)
                        reached = descendants(net.trips.iloc[selected], roots) - roots
                        prov = net.trips.iloc[selected].copy()
                        prov["model_origin"] = prov.route_id.astype(str).map(origins)
                        prov["eligible"] = prov.index.isin(eligible)
                        prov["direct"] = prov.index.isin(roots)
                        prov["reachable"] = prov.index.isin(reached)
                        results["provenance.parquet"] = (
                            prov.groupby("model_origin")[
                                ["eligible", "direct", "reachable"]
                            ]
                            .sum()
                            .reset_index()
                        )
                        if rep < 3:
                            oracle_part = previous / "partitions" / key
                            verify_snapshot(oracle_part)
                            reference = pd.read_parquet(oracle_part / "metrics.parquet")
                            cols = [
                                "factor",
                                "amplitude_s",
                                "threshold_s",
                                "metric",
                                "contrast",
                            ]
                            joined = metrics.loc[
                                metrics.amplitude_s.isin([0, 300])
                            ].merge(
                                reference,
                                on=cols,
                                suffixes=("_c4", "_c3"),
                                how="outer",
                                indicator=True,
                                validate="one_to_one",
                            )
                            assert joined["_merge"].eq("both").all()
                            np.testing.assert_allclose(
                                joined.value_c4,
                                joined.value_c3,
                                atol=1e-6,
                                rtol=0,
                                equal_nan=True,
                            )
                            assert joined.n_c4.equals(joined.n_c3)
                            results["oracle.parquet"] = pd.DataFrame(
                                [
                                    {
                                        "metric_rows": len(joined),
                                        "max_abs_difference_s": float(
                                            abs(joined.value_c4 - joined.value_c3).max()
                                        ),
                                    }
                                ]
                            )
                        if (
                            day == raw["days"][0]
                            and rep == 0
                            and source == raw["sources"][0]
                        ):
                            i = raw["layover_factors"].index(1)
                            results["events.parquet"] = pd.concat(
                                [
                                    to_events(
                                        variants[1],
                                        selected,
                                        delays[i, raw["shock_delays_s"].index(a)],
                                        f"C4-m1-a{a}",
                                        day_seed,
                                    ).assign(factor=1.0, amplitude_s=a)
                                    for a in [0, 300]
                                ],
                                ignore_index=True,
                            )
                            reference = pd.read_parquet(
                                previous / "partitions" / key / "events.parquet"
                            )
                            event_join = results["events.parquet"].merge(
                                reference,
                                on=["trip_id", "stop_sequence", "amplitude_s"],
                                suffixes=("_c4", "_c3"),
                                how="outer",
                                indicator=True,
                                validate="one_to_one",
                            )
                            assert event_join["_merge"].eq("both").all()
                            for col in [
                                "arr_ts",
                                "dep_ts",
                                "arr_delay_s",
                                "dep_delay_s",
                            ]:
                                np.testing.assert_allclose(
                                    event_join[f"{col}_c4"],
                                    event_join[f"{col}_c3"],
                                    atol=1e-6,
                                    rtol=0,
                                )
                        elapsed = time.monotonic() - start
                        results["timing.parquet"] = pd.DataFrame(
                            [{"elapsed_before_write_s": elapsed}]
                        )
                        labels = {
                            "scope": scope,
                            "source": anchor,
                            "service_date": day,
                            "replication": rep,
                            "seed": day_seed,
                        }
                        write_partition(
                            output,
                            key,
                            {
                                name: frame.assign(**labels)
                                for name, frame in results.items()
                            },
                        )
                        del delays
                        LOG.info("C4 %s %.2f s", key, elapsed)
        if stage == "gate":
            gate = {
                "matched_c3_units": 54,
                "elapsed_s": time.monotonic() - began,
                "full_n_complete": False,
            }
            (output / "gate.json").write_text(json.dumps(gate, indent=2) + "\n")
            LOG.info("bramka C3 ukończona: 54 jednostki")
    return output


def main():
    """Uruchamia bramkę zgodności lub pełny skan C4 N=30."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--gate-only", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    run_full(args.design, args.output, resume=args.resume, gate_only=args.gate_only)


if __name__ == "__main__":
    main()
