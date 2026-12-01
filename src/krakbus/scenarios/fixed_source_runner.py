"""Odrębny runner diagnostycznego eksperymentu C3 z niezmienną dawką."""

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
from krakbus.scenarios.fixed_source import fixed_forcing, fixed_pair, inject_fixed
from krakbus.scenarios.protocol import SegmentShock, replication_seeds
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.shocks import shock_exposure
from krakbus.scenarios.threshold_inputs import load_design, prepare_inputs
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

LOG = logging.getLogger(__name__)
ORACLE_SHA = "9d7d7c25baf49644b3f4ea8e13cbef0ed2b173c5d8e6510a7e6113c16cbcaeea"


def run_fixed_sources(design: Path, output: Path, *, resume=False):
    """Wykonuje C3 N=3/dzień i porównuje kontrolę ze zdarzeniami C2.

    Args:
        design: Historyczny YAML z zamrożonymi źródłami, dniami i mnożnikami.
        output: Nowy katalog C3 z kontrolą tożsamości i atomowymi partycjami.
        resume: Czy zweryfikować i pominąć ukończone partycje tego uruchomienia.

    Returns:
        Katalog wejść, zamrożonych przyrostów, ekspozycji, metryk i chronologii.

    Raises:
        ValueError: Zmienione źródła, referencja C2 lub tożsamość wznowienia.
        AssertionError: Zmiana dawki, wymuszeń, chronologii lub kontrolnych zdarzeń.
    """
    raw = load_design(design)
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    model = replace(cfg.model, min_travel_s=1.0)
    oracle = ROOT / "data/processed/scenarios/m5-reserve-shock-c2-smoke-v1"
    if sha256(oracle / "run.json") != ORACLE_SHA:
        raise ValueError("zmieniona referencja C2")
    sources = {
        "design.yaml": design,
        "protocol.md": ROOT / "docs/experiments/REZERWA_STALE_ZRODLA.md",
        "plan-protocol.md": ROOT / "docs/experiments/REZERWA_PLAN_ODJAZDOW.md",
        "c2-run.json": oracle / "run.json",
    }
    expected = {name: sha256(path) for name, path in sources.items()}
    for kind in ["training", "evaluation", "registry"]:
        spec = raw["model"][kind]
        sources[f"{kind}-origin.json"] = ROOT / spec["path"] / "snapshot.json"
        expected[f"{kind}-origin.json"] = spec["sha256"]
    for name, h in verify_snapshot(ROOT / raw["model"]["registry"]["path"])[
        "files"
    ].items():
        sources[f"models/{name}"] = ROOT / raw["model"]["registry"]["path"] / name
        expected[f"models/{name}"] = h
    for scope in raw["scopes"]:
        key = f"{scope}-{raw['sources'][0]['anchor_route']}-{raw['days'][0]}-0000"
        part = oracle / "partitions" / key
        record = verify_snapshot(part)
        sources[f"c2-{scope}-events.parquet"] = part / "events.parquet"
        expected[f"c2-{scope}-events.parquet"] = record["files"]["events.parquet"]
    seeds = list(replication_seeds(raw["base_seed"], 30)[:3])
    identity = {
        "revision": "C3-fixed-keys-and-forcing-v1",
        "source_design": raw,
        "seeds_from_n30": seeds,
        "replications": 3,
        "amplitudes_s": [0, 300],
        "min_travel_s": 1.0,
        "inputs": inputs.fingerprints,
        "origins": origins,
        "sources": expected,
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
        control = variants[1]
        longest = max(variants.values(), key=lambda n: n.stop_times.dep_s.max())
        frozen_keys = {
            s["anchor_route"]: shock_exposure(
                control,
                (SegmentShock(s["from_stop"], s["to_stop"], *raw["window_s"], 300),),
            )
            for s in raw["sources"]
        }
        for rep, seed in enumerate(seeds):
            wanted = [
                f"{scope}-{s['anchor_route']}-{day}-{rep:04d}"
                for scope in raw["scopes"]
                for s in raw["sources"]
            ]
            forcing_key = f"forcing-{day}-{rep:04d}"
            if completed_partition(output, forcing_key) and all(
                completed_partition(output, k) for k in wanted
            ):
                continue
            day_seed = CalibrationContext.day_seed(seed, day)
            noise = draw_noise(longest, model, day_seed)
            frozen = {
                m: fixed_forcing(control, n, noise, model) for m, n in variants.items()
            }
            if not completed_partition(output, forcing_key):
                write_partition(
                    output,
                    forcing_key,
                    {
                        "increments.parquet": pd.DataFrame(
                            {"increment_s": base_increments(control, noise, model)}
                        ),
                        "delta.parquet": pd.DataFrame(
                            {"trip_id": net.trips.index, "delta_s": noise.delta}
                        ),
                    },
                )
            for scope in raw["scopes"]:
                active = set(net.trips.route_id.astype(str))
                routes = sorted(
                    active if scope == "city_active_per_day" else active & set(accepted)
                )
                ends = inputs.boundary.draw(net, routes, day_seed)
                selected = select_trips(net, routes)
                references = {}
                for m, target in variants.items():
                    starts = chronological_boundary(
                        target, selected, frozen[m], model, ends
                    )
                    ref = run_chronological(target, selected, frozen[m], model, starts)
                    zero = run_chronological(
                        target,
                        selected,
                        inject_fixed(
                            target,
                            frozen[m],
                            frozen_keys[raw["sources"][0]["anchor_route"]],
                            0,
                        ),
                        model,
                        starts,
                    )
                    assert np.array_equal(ref, zero, equal_nan=True)
                    references[m] = ref
                for source in raw["sources"]:
                    key = f"{scope}-{source['anchor_route']}-{day}-{rep:04d}"
                    if completed_partition(output, key):
                        continue
                    keys = frozen_keys[source["anchor_route"]]
                    save = (
                        day == raw["days"][0]
                        and rep == 0
                        and source == raw["sources"][0]
                    )
                    results = {}
                    doses = []
                    for m, target in variants.items():
                        tables = fixed_pair(
                            net,
                            target,
                            model,
                            frozen[m],
                            ends,
                            routes,
                            keys,
                            raw,
                            save_events=save and m == 1,
                            reference=references[m],
                        )
                        doses.append(
                            tables["chronology.parquet"]
                            .loc[
                                lambda d: d.amplitude_s.eq(300),
                                ["nominal_dose_s", "effective_dose_s"],
                            ]
                            .to_numpy()[0]
                        )
                        for name, frame in tables.items():
                            results.setdefault(name, []).append(frame.assign(factor=m))
                    np.testing.assert_allclose(
                        np.array(doses),
                        np.repeat(np.array(doses[:1]), len(doses), axis=0),
                        atol=1e-6,
                        rtol=0,
                    )
                    combined = {
                        name: pd.concat(frames, ignore_index=True)
                        for name, frames in results.items()
                    }
                    if save:
                        previous = pd.read_parquet(
                            output / "partitions/inputs" / f"c2-{scope}-events.parquet"
                        )
                        cols = ["trip_id", "stop_sequence", "amplitude_s"]
                        merged = combined["events.parquet"].merge(
                            previous,
                            on=cols,
                            suffixes=("_c3", "_c2"),
                            validate="one_to_one",
                            how="outer",
                            indicator=True,
                        )
                        assert merged["_merge"].eq("both").all()
                        error = 0.0
                        for col in ["arr_ts", "dep_ts", "arr_delay_s", "dep_delay_s"]:
                            np.testing.assert_allclose(
                                merged[f"{col}_c3"],
                                merged[f"{col}_c2"],
                                atol=1e-6,
                                rtol=0,
                            )
                            error = max(
                                error,
                                float(
                                    abs(merged[f"{col}_c3"] - merged[f"{col}_c2"]).max()
                                ),
                            )
                        combined["oracle.parquet"] = pd.DataFrame(
                            [{"max_abs_difference_s": error, "event_keys": len(merged)}]
                        )
                    labels = {
                        "scope": scope,
                        "source": source["anchor_route"],
                        "service_date": day,
                        "replication": rep,
                        "seed": day_seed,
                    }
                    write_partition(
                        output,
                        key,
                        {
                            name: frame.assign(**labels)
                            for name, frame in combined.items()
                        },
                    )
                    LOG.info("C3 ukończono %s", key)
    return output


def main():
    """Uruchamia odrębny diagnostyczny C3 N=3, bez automatycznego pełnego skanu."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    run_fixed_sources(args.design, args.output, resume=args.resume)


if __name__ == "__main__":
    main()
