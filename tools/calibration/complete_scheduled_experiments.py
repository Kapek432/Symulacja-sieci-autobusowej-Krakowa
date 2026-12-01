"""Domyka skany rezerwy, kaskad i gamma na nowym zamrożonym rejestrze."""

import argparse
import copy
import json
import logging

import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.fixed_source import fixed_forcing, fixed_pair
from krakbus.scenarios.protocol import SegmentShock, replication_seeds
from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.shocks import shock_exposure
from krakbus.scenarios.threshold_inputs import prepare_inputs, scope_routes
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)

LOG = logging.getLogger(__name__)


def save_design(path, raw):
    """Zapisuje nowy projekt albo sprawdza identyczność przy wznowieniu."""
    text = yaml.safe_dump(raw, sort_keys=False, allow_unicode=True)
    if path.exists() and path.read_text() != text:
        raise ValueError("Zmieniony projekt " + str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def prepare_design():
    """Przypina nowe modele, zachowując historyczne dni i 27-liniowy panel."""
    raw = yaml.safe_load((ROOT / "docs/experiments/REZERWA_PROTOKOL.yaml").read_text())
    old = verify_snapshot(ROOT / raw["model"]["registry"]["path"])
    raw["network_routes"] = sorted(map(str, old["metadata"]["accepted_routes"]))
    for name, path in [
        ("registry", "configs/calib/scheduled-start-v2"),
        ("training", "data/processed/scheduled-start-refit-v1/training"),
        ("evaluation", "data/processed/scheduled-start-refit-v1/corridor-inputs"),
    ]:
        record = verify_snapshot(ROOT / path)
        raw["model"][name] = {
            "path": path,
            "sha256": sha256(ROOT / path / "snapshot.json"),
            "files": len(record["files"]),
        }
    raw["model"].update(
        revision="scheduled-start-v2", min_travel_s=1.0, not_before_schedule=True
    )
    raw["status"] = "scheduled-start-refit"
    return raw


def scalar_reference(raw, output):
    """Tworzy niezależne skalarne C3 dla trzech pierwszych powtórzeń C4.

    Args:
        raw: Nowy projekt z niezmienioną siatką dni, mnożników i odcinków.
        output: Nowy katalog referencji, wznawiany wyłącznie ze zgodną tożsamością.

    Returns:
        Katalog 54 jednostek referencyjnych; metryki dla dawek 0 i 300 s.
    """
    inputs, cfg, origins, accepted = prepare_inputs(raw)
    model = cfg.model
    seeds = list(replication_seeds(raw["base_seed"], 30)[:3])
    identity = {
        "revision": "scheduled-scalar-reference-v1",
        "source_design": raw,
        "inputs": inputs.fingerprints,
        "origins": origins,
        "seeds": seeds,
        "runtime": runtime_fingerprint(
            ROOT, extra_files=("tools/calibration/complete_scheduled_experiments.py",)
        ),
    }
    open_run(output, identity, resume=output.exists())
    if not completed_partition(output, "inputs"):
        sources = {
            f"{kind}-origin.json": ROOT / raw["model"][kind]["path"] / "snapshot.json"
            for kind in ["registry", "training", "evaluation"]
        }
        record = verify_snapshot(ROOT / raw["model"]["registry"]["path"])
        sources.update(
            {
                f"models/{n}": ROOT / raw["model"]["registry"]["path"] / n
                for n in record["files"]
            }
        )
        tables = {"boundary.parquet": inputs.boundary.table}
        for day, net in inputs.networks.items():
            for name, frame in [
                ("trips", net.trips.reset_index()),
                ("stop_times", net.stop_times),
                ("segments", net.segments.reset_index()),
            ]:
                tables[f"network/{day}/{name}.parquet"] = frame
        write_partition(
            output,
            "inputs",
            tables,
            sources=sources,
            expected_sources={n: sha256(p) for n, p in sources.items()},
        )
    for day in raw["days"]:
        net = inputs.networks[day]
        variants = {
            m: materialize_reserve(net, model, m)[0] for m in raw["layover_factors"]
        }
        keys = {
            s["anchor_route"]: shock_exposure(
                variants[1],
                (SegmentShock(s["from_stop"], s["to_stop"], *raw["window_s"], 300),),
            )
            for s in raw["sources"]
        }
        longest = max(variants.values(), key=lambda n: n.stop_times.dep_s.max())
        for rep, seed in enumerate(seeds):
            wanted = [
                f"{scope}-{s['anchor_route']}-{day}-{rep:04d}"
                for scope in raw["scopes"]
                for s in raw["sources"]
            ]
            if all(completed_partition(output, k) for k in wanted):
                continue
            day_seed = CalibrationContext.day_seed(seed, day)
            noise = draw_noise(longest, model, day_seed)
            frozen = {
                m: fixed_forcing(variants[1], n, noise, model)
                for m, n in variants.items()
            }
            write_partition(
                output,
                f"forcing-{day}-{rep:04d}",
                {
                    "increments.parquet": pd.DataFrame(
                        {"increment_s": base_increments(variants[1], noise, model)}
                    ),
                    "delta.parquet": pd.DataFrame(
                        {"trip_id": net.trips.index, "delta_s": noise.delta}
                    ),
                },
            ) if not completed_partition(output, f"forcing-{day}-{rep:04d}") else None
            for scope in raw["scopes"]:
                routes = scope_routes(raw, scope, net.trips.route_id, accepted)
                selected = select_trips(net, routes)
                ends = inputs.boundary.draw(net, routes, day_seed)
                references = {
                    m: run_chronological(
                        target,
                        selected,
                        frozen[m],
                        model,
                        chronological_boundary(
                            target, selected, frozen[m], model, ends
                        ),
                    )
                    for m, target in variants.items()
                }
                for source in raw["sources"]:
                    key = f"{scope}-{source['anchor_route']}-{day}-{rep:04d}"
                    if completed_partition(output, key):
                        continue
                    save = (
                        day == raw["days"][0]
                        and rep == 0
                        and source == raw["sources"][0]
                    )
                    results = {}
                    for m, target in variants.items():
                        tables = fixed_pair(
                            net,
                            target,
                            model,
                            frozen[m],
                            ends,
                            routes,
                            keys[source["anchor_route"]],
                            raw,
                            save_events=save and m == 1,
                            reference=references[m],
                        )
                        for name, frame in tables.items():
                            results.setdefault(name, []).append(frame.assign(factor=m))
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
                            name: pd.concat(frames, ignore_index=True).assign(**labels)
                            for name, frames in results.items()
                        },
                    )
                    LOG.info("Referencja skalarna %s", key)
    (output / "checks.json").write_text(
        json.dumps(
            {"complete": True, "units": 54, "run_sha256": sha256(output / "run.json")},
            indent=2,
        )
        + "\n"
    )
    return output


def main():
    """Uruchamia samą referencję albo pełny łańcuch skanów i raportów."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--phase", choices=["reference", "scans", "full"], default="full"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    root = ROOT / "data/processed/scheduled-start-refit-v1"
    raw = prepare_design()
    base = ROOT / "configs/experiments/scheduled-start-v2"
    if args.phase != "scans":
        scalar_reference(raw, root / "reserve-scalar-v1")
    else:
        reference = root / "reserve-scalar-v1"
        checks = json.loads((reference / "checks.json").read_text())
        if not checks.get("complete") or checks["run_sha256"] != sha256(
            reference / "run.json"
        ):
            raise ValueError("Nieukończona lub zmieniona referencja skalarna")
    raw = copy.deepcopy(raw)
    raw["references"] = {
        "c3": {
            "path": str((root / "reserve-scalar-v1").relative_to(ROOT)),
            "sha256": sha256(root / "reserve-scalar-v1/run.json"),
        }
    }
    design = save_design(base / "reserve-scan.yaml", raw)
    if args.phase == "reference":
        return
    from krakbus.scenarios.bunching_report import report_bunching
    from krakbus.scenarios.bunching_runner import run_bunching
    from krakbus.scenarios.cascade_report import report_cascades
    from krakbus.scenarios.cascade_runner import run_cascades
    from krakbus.scenarios.full_fixed_report import report_full
    from krakbus.scenarios.full_fixed_runner import run_full

    run_full(
        design, root / "reserve-scan-v1", resume=(root / "reserve-scan-v1").exists()
    )
    report_full(root / "reserve-scan-v1")
    raw["references"]["c4"] = {
        "path": str((root / "reserve-scan-v1").relative_to(ROOT)),
        "sha256": sha256(root / "reserve-scan-v1/run.json"),
    }
    cascade_design = save_design(base / "cascade-scan.yaml", raw)
    for mode in ["smoke", "full"]:
        output = root / f"cascade-{mode}-v1"
        run_cascades(
            output,
            mode=mode,
            resume=output.exists(),
            smoke_reference=root / "cascade-smoke-v1" if mode == "full" else None,
            design=cascade_design,
        )
        report_cascades(output)
    if args.phase == "scans":
        return
    for mode in ["smoke", "full"]:
        output = root / f"bunching-{mode}-v1"
        run_bunching(
            output,
            mode=mode,
            resume=output.exists(),
            smoke_reference=root / "bunching-smoke-v1" if mode == "full" else None,
            design=design,
        )
        report_bunching(output)


if __name__ == "__main__":
    main()
