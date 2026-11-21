"""Ponawia nową linię do Areny z końcowym rejestrem, profilami CALIB i bramką smoke."""

import argparse
import json
import logging
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml
from extended_test_inputs import (
    build_network,
    evaluation_index,
    reuse_prior_days,
    source_lineage,
)

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.scenarios.new_line_audit import audit_trajectory
from krakbus.scenarios.new_line_noise import extend_base_noise, remap_new_line_noise
from krakbus.scenarios.new_line_profiles import load_new_line_design
from krakbus.scenarios.new_line_runner import _materialize, _score, _settings
from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)

logger = logging.getLogger(__name__)


def bundles_for(base, registry, origins, route):
    """Przenosi lokalne parametry dawców na nową linię bez zmiany istniejących linii."""
    bundles = {}
    for label in ("frequent", "139", "124"):
        if label == "frequent":
            local = registry.groups[label]
        else:
            if origins.get(label) != "route":
                raise ValueError("brak lokalnego modelu dawcy " + label)
            local = base.routes[label]
        bundles[label] = replace(base, routes=base.routes | {route: local})
    return bundles


def simulate_seed(original, plans, base, bundles, settings, seed):
    """Sprawdza 13 wariantów na wspólnym szumie i zachowanie trajektorii oryginału."""
    targets = list(plans.values())
    bank_net = max(targets, key=lambda net: len(net.segments))
    horizon = max(
        float(net.stop_times[["arr_s", "dep_s"]].max().max()) for net in targets
    )
    actual_seed = CalibrationContext.day_seed(seed, original.service_date)
    noise = draw_noise(original, base, actual_seed)
    bank = extend_base_noise(original, noise, bank_net, base, actual_seed, horizon)
    reference = run_chronological(
        original, np.arange(len(original.trips)), noise, base, {}
    )
    old_keys = pd.MultiIndex.from_frame(
        original.stop_times[["trip_id", "stop_sequence"]]
    )
    scores, route_scores, audits = [], [], []
    for (day, offer, headway), net in plans.items():
        candidates = bundles.items() if offer == "new_line" else [("shared", base)]
        for label, model in candidates:
            mapped = remap_new_line_noise(
                original, bank, net, model, actual_seed, bank_network=bank_net
            )
            delay = (
                reference
                if offer == "baseline"
                else run_chronological(
                    net, np.arange(len(net.trips)), mapped, model, {}
                )
            )
            audit = audit_trajectory(net, delay, model)
            keys = pd.MultiIndex.from_frame(
                net.stop_times[["trip_id", "stop_sequence"]]
            )
            positions = keys.get_indexer(old_keys)
            if (positions < 0).any():
                raise ValueError("brak oryginalnych zdarzeń w wariancie")
            error = float(np.max(np.abs(delay[positions] - reference)))
            if error > 1e-6:
                raise ValueError("zmieniona trajektoria istniejącego kursu")
            labels = {
                "day": day,
                "seed": seed,
                "offer": offer,
                "headway_s": headway,
                "model": label,
            }
            metrics, routes = _score(net, delay, labels, settings)
            scores.append(metrics)
            route_scores.append(routes)
            audits.append({**labels, **audit, "original_error_s": error})
    return {
        "metrics.parquet": pd.concat(scores, ignore_index=True),
        "routes.parquet": pd.concat(route_scores, ignore_index=True),
        "audit.parquet": pd.DataFrame(audits),
    }


def require_smoke(identity, source):
    """Wymaga zgodnych wejść i wszystkich planów oraz replikacji smoke."""
    old = json.loads((source / "run.json").read_text())["identity"]
    checks = json.loads((source / "checks.json").read_text())
    required = {
        key
        for day in identity["days"]
        for key in ("plans-" + day, f"{day}-s{identity['seeds'][0]}")
    }
    if (
        old.get("mode") != "smoke"
        or any(old.get(k) != v for k, v in identity.items() if k != "mode")
        or not checks.get("complete")
        or set(checks.get("partitions", [])) != required
        or checks.get("run_sha256") != sha256(source / "run.json")
    ):
        raise ValueError("niezgodny lub nieukończony smoke")
    for key in required:
        if not completed_partition(source, key):
            raise ValueError("brak partycji smoke")
    return sha256(source / "run.json")


def run(root, decision_path, output, mode, smoke_reference=None):
    """Uruchamia jedną replikację na dobę w smoke, a 30 dopiero po zgodnym smoke."""
    if mode not in {"smoke", "full"}:
        raise ValueError("nieobsługiwany tryb")
    if mode == "full" and smoke_reference is None:
        raise ValueError("full wymaga smoke")
    frozen = root / "selected-model"
    record = verify_snapshot(frozen)
    decision = yaml.safe_load(decision_path.read_text())
    if (
        sha256(frozen / "snapshot.json") != decision["selected_model_snapshot_sha256"]
        or {k: v for k, v in decision.items() if k != "selected_model_snapshot_sha256"}
        != record["metadata"]
    ):
        raise ValueError("zmieniony wybór modelu SELECT")
    if decision["chosen_des_variant"] != "m3":
        raise ValueError("adapter wymaga pełnego DES")
    registry_path = frozen / "models"
    verify_snapshot(registry_path)
    if sha256(registry_path / "snapshot.json") != decision["registry_sha256"]:
        raise ValueError("zmieniony rejestr")
    selection = json.loads((frozen / "selection-run.json").read_text())["identity"]
    cohort = root / "cohort-inputs"
    cohorts = verify_snapshot(cohort)["metadata"]["cohorts"]
    raw = root / "raw-inputs"
    sources = source_lineage(root, selection)
    for name, checksum in selection["runtime"].items():
        if sha256(ROOT / name) != checksum:
            raise ValueError("zmieniony kod oceny: " + name)
    prepared = root / "scenario-arena-gtfs"
    preparation = verify_snapshot(prepared)
    if (
        preparation["metadata"]["calib_days"] != cohorts["calib"]
        or preparation["metadata"]["test_days"] != cohorts["test"]
    ):
        raise ValueError("niezgodne dni profili dawców")
    config = ROOT / "configs/final/v1/calibration.yaml"
    design_path = ROOT / "docs/experiments/M5_S6_PROTOKOL.yaml"
    for name, path in {
        "config.yaml": config,
        "design.yaml": design_path,
        "cohort.json": cohort / "snapshot.json",
        "raw.json": raw / "snapshot.json",
        "training.json": root / "training/snapshot.json",
    }.items():
        if preparation["sources"][name] != sha256(path):
            raise ValueError("zmienione źródło przygotowania " + name)
    design = load_new_line_design(design_path)
    settings = _settings(config)
    settings["base_seed"] = decision["seeds"][0]
    settings["replications"] = len(decision["seeds"])
    settings["bootstrap_seed"] = 69003
    if settings["model_bundles"] != ["frequent", "139", "124"]:
        raise ValueError("niezgodni dawcy parametrów")
    profiles = pd.read_parquet(prepared / "profiles.parquet")
    identity = {
        "mode": mode,
        "days": cohorts["test"],
        "seeds": decision["seeds"],
        "settings": settings,
        "model": sha256(frozen / "snapshot.json"),
        "raw": sources["raw"],
        "cohorts": sources["cohorts"],
        "preparation": sha256(prepared / "snapshot.json"),
        "config": sha256(config),
        "design": sha256(design_path),
        "runtime": runtime_fingerprint(
            ROOT, extra_files=(str(Path(__file__).resolve().relative_to(ROOT)),)
        ),
        "interpretation": "direct_relations_hypothetical_line_and_cost_matched_strengthening",
        "day_seed": "CalibrationContext.day_seed",
        "boundary": "zero",
    }
    if mode == "full":
        identity["smoke_sha256"] = require_smoke(identity, smoke_reference)
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            (
                "seeds",
                "model",
                "design",
                "settings",
                "config",
                "mode",
                "boundary",
                "day_seed",
            ),
        )
        verify_snapshot(raw)
        registry = ModelRegistry.load(registry_path)
        index = evaluation_index(root)
        seeds = identity["seeds"][:1] if mode == "smoke" else identity["seeds"]
        total = len(identity["days"]) * len(seeds)
        done = sum(
            completed_partition(output, f"{day}-s{seed}")
            for day in identity["days"]
            for seed in seeds
        )
        completed = []
        maximum = 0.0

        def progress(status, **extra):
            atomic_write_bytes(
                output / "progress.json",
                (
                    json.dumps(
                        {
                            "status": status,
                            "mode": mode,
                            "completed_pairs": done,
                            "planned_pairs": total,
                            "variants_per_pair": 13,
                            **extra,
                        },
                        indent=2,
                    )
                    + "\n"
                ).encode(),
            )

        for day in identity["days"]:
            plan_key = "plans-" + day
            completed.append(plan_key)
            pending = [
                seed
                for seed in seeds
                if not completed_partition(output, f"{day}-s{seed}")
            ]
            if pending:
                progress("planning", day=day)
                net = build_network(index, day, "Europe/Warsaw")
                cfg, origins = registry.resolve(sorted(net.trips.route_id.unique()))
                base = cfg.model
                if (
                    not base.not_before_schedule
                    or base.min_travel_s != 1
                    or base.gamma != 0
                ):
                    raise ValueError("niezgodna reguła modelu")
                bundles = bundles_for(base, registry, origins, design["route_id"])
                minimum = max(
                    settings["min_turnaround_s"],
                    *(
                        m.routes[design["route_id"]].loop.l_min_s
                        for m in bundles.values()
                    ),
                )
                if minimum != preparation["metadata"]["turnaround_s"]:
                    raise ValueError(
                        "końcowy model wymaga ponownego audytu obrotu i budżetu"
                    )
                day_design = {**design, "days": [day], "settings": settings}
                plans, tables = _materialize(
                    SimpleNamespace(networks={day: net}),
                    profiles,
                    day_design,
                    bundles,
                    settings,
                )
                resources = tables["resources.parquet"]
                if not resources.loc[
                    resources.offer.eq("strengthening"), "budget_matched"
                ].all():
                    raise ValueError("nieporównywalny budżet wzmocnienia")
                if not completed_partition(output, plan_key):
                    write_partition(output, plan_key, tables)
                del tables
            for seed in seeds:
                key = f"{day}-s{seed}"
                completed.append(key)
                if not completed_partition(output, key):
                    progress("running", day=day, seed=seed)
                    tables = simulate_seed(net, plans, base, bundles, settings, seed)
                    write_partition(output, key, tables)
                    done += 1
                    logger.info("Arena %s seed %s: %s/%s par", day, seed, done, total)
                    del tables
                audit = pd.read_parquet(output / "partitions" / key / "audit.parquet")
                maximum = max(maximum, float(audit.original_error_s.max()))
                progress("running", day=day, seed=seed)
        checks = {
            "complete": all(completed_partition(output, key) for key in completed),
            "partitions": completed,
            "original_trajectory_max_error_s": maximum,
            "run_sha256": sha256(output / "run.json"),
        }
        if not checks["complete"]:
            raise ValueError("brak wymaganych partycji")
        atomic_write_bytes(
            output / "checks.json", (json.dumps(checks, indent=2) + "\n").encode()
        )
        progress("complete", original_trajectory_max_error_s=maximum)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--mode", choices=["smoke", "full"], default="smoke")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--smoke-reference", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.decision.resolve(),
        args.out or args.root / ("scenario-arena-" + args.mode),
        args.mode,
        args.smoke_reference,
    )
