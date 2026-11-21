"""Ocenia zamrożone prognozy przestrzenne i lokalne modele przy jednakowych warunkach brzegowych."""

import argparse
import json
import logging
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from extended_test_inputs import (
    build_network,
    evaluation_index,
    reuse_prior_days,
    source_lineage,
)
from run_final_selection import score_stream

from krakbus.calib.context import CalibrationContext
from krakbus.calib.empirical_boundary import EmpiricalBoundary
from krakbus.calib.fit import exclusive_run
from krakbus.calib.leave_line_out import plan_frame
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from krakbus.validation.inputs import _observation
from krakbus.validation.predict import simulate_variant

logger = logging.getLogger(__name__)


def local_frames(net, cfg, routes, bank, seeds):
    """Stosuje ten sam bank CALIB i wybrane sześć linii co w zamrożonej prognozie."""
    cfg = replace(cfg, boundary="observed")
    for seed in seeds:
        day_seed = CalibrationContext.day_seed(seed, net.service_date)
        ends = bank.draw(net, routes, day_seed)
        yield simulate_variant(net, cfg, routes, day_seed, ends, "m3")


def run(root, spatial_path, decision_path, output):
    """Ocenia zwykły i nietypowy TEST bez dopasowania ani zmiany zamrożonych prognoz."""
    spatial = ModelRegistry.load(spatial_path)
    routes = list(spatial.excluded_routes)
    require_loo_freeze(spatial, routes)
    freeze = yaml.safe_load((spatial_path / "loo_freeze.yaml").read_text())
    artifact = Path(freeze["artifact"])
    frozen = verify_snapshot(artifact)
    predictions = artifact / "predictions"
    prediction = verify_snapshot(predictions)["metadata"]
    decision = yaml.safe_load(decision_path.read_text())
    selected = root / "selected-model"
    chosen = verify_snapshot(selected)
    if (
        sha256(selected / "snapshot.json") != decision["selected_model_snapshot_sha256"]
        or {k: v for k, v in decision.items() if k != "selected_model_snapshot_sha256"}
        != chosen["metadata"]
    ):
        raise ValueError("zmieniona decyzja SELECT")
    registry_path = selected / "models"
    verify_snapshot(registry_path)
    registry = ModelRegistry.load(registry_path)
    if (
        registry.hashes != spatial.hashes
        or sha256(registry_path / "snapshot.json") != decision["registry_sha256"]
    ):
        raise ValueError("różne warstwy wspólne lub rejestr")
    if (
        decision["chosen_des_variant"] != "m3"
        or prediction["seeds"] != decision["seeds"]
    ):
        raise ValueError("niezgodne warianty lub seedy")
    selection = json.loads((selected / "selection-run.json").read_text())["identity"]
    for name, checksum in selection["runtime"].items():
        if sha256(ROOT / name) != checksum:
            raise ValueError("zmieniony kod oceny: " + name)
    cohort = root / "cohort-inputs"
    cohorts = verify_snapshot(cohort)["metadata"]["cohorts"]
    raw = root / "raw-inputs"
    sources = source_lineage(root, selection)
    if prediction["provenance"]["cohort_sha256"] != selection["cohorts"]:
        raise ValueError("prognoza dotyczy innej kohorty")
    bank_table = pd.read_parquet(predictions / "bank.parquet")
    if (
        not set(bank_table.service_date).issubset(cohorts["calib"])
        or set(bank_table.route_id.astype(str)) & set(routes)
        or not np.isfinite(bank_table.end_delay_s).all()
    ):
        raise ValueError("nieprawidłowy trening banku startów")
    bank = EmpiricalBoundary(
        bank_table,
        spatial.assignments,
        tuple(prediction["training_routes"]),
        tuple(prediction["excluded_routes"]),
    )
    local_cfg, origins = registry.resolve(routes)
    if any(origins[r] != "route" for r in routes):
        raise ValueError("brak indywidualnego modelu chronionej linii")
    dates = {
        **dict.fromkeys(cohorts["test"], "test"),
        **dict.fromkeys(cohorts["special_test"], "special_test"),
    }
    identity = {
        "days": dates,
        "routes": routes,
        "seeds": decision["seeds"],
        "spatial_artifact": sha256(artifact / "snapshot.json"),
        "predictions": sha256(predictions / "snapshot.json"),
        "selected_model": sha256(selected / "snapshot.json"),
        "raw": sources["raw"],
        "cohorts": sources["cohorts"],
        "boundary_bank": sha256(predictions / "bank.parquet"),
        "boundary": "same_empirical_CALIB_bank",
        "network_scope": "six_protected_routes_with_external_predecessors_from_bank",
        "variants": ["spatial", "local_matched", "schedule"],
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/calibration/run_final_selection.py",
                str(Path(__file__).resolve().relative_to(ROOT)),
            ),
        ),
        "interpretation": "held_out_six_lines_together_vs_individual_fits_same_boundary",
    }
    if frozen["metadata"].get("predictions") is not None:
        logger.info("Zamrożony artefakt przestrzenny zweryfikowany")
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            (
                "seeds",
                "routes",
                "spatial_artifact",
                "predictions",
                "selected_model",
                "boundary_bank",
                "variants",
            ),
        )
        verify_snapshot(raw)
        index = evaluation_index(root)
        for day, cohort_name in sorted(dates.items()):
            if completed_partition(output, day):
                continue
            progress = {
                "status": "running",
                "day": day,
                "completed_days": sum(completed_partition(output, d) for d in dates),
                "planned_days": len(dates),
            }
            atomic_write_bytes(
                output / "progress.json",
                (json.dumps(progress, indent=2) + "\n").encode(),
            )
            net = build_network(index, day, "Europe/Warsaw")
            events = pd.read_parquet(cohort / "events" / f"{day}.parquet")
            observed = _observation(events, plan_frame(net))
            observed = observed.loc[
                observed.route_id.astype(str).isin(routes)
                & np.isfinite(observed.arr_delay_s),
                KEY + ["route_id", "arr_delay_s"],
            ]
            if observed.empty:
                raise ValueError("brak GPS chronionych linii dla " + day)
            spatial_cfg, _ = spatial.resolve(routes, leave_line_out=True)
            if day in prediction["parts"]:
                part = root / "spatial-parts" / day
                verify_snapshot(part)
                if sha256(part / "snapshot.json") != prediction["parts"][day]:
                    raise ValueError("zmieniona dzienna prognoza")
                forecast = pd.read_parquet(part / "events.parquet")
                reproduced = next(
                    local_frames(net, spatial_cfg, routes, bank, identity["seeds"][:1])
                )
                frozen_first = (
                    forecast.loc[forecast.replication.eq(identity["seeds"][0])]
                    .set_index(KEY)
                    .arr_delay_s
                )
                replica = reproduced.set_index(KEY).arr_delay_s.reindex(
                    frozen_first.index
                )
                np.testing.assert_allclose(replica, frozen_first, atol=1e-6, rtol=0)
                spatial_frames = (
                    forecast.loc[forecast.replication.eq(seed)]
                    for seed in identity["seeds"]
                )
            elif sources["cohorts"] != selection["cohorts"] and day in cohorts["test"]:
                spatial_frames = local_frames(
                    net, spatial_cfg, routes, bank, identity["seeds"]
                )
            else:
                raise ValueError("brak zamrożonej prognozy dla " + day)
            means, runs = [], []
            for variant, frames in [
                ("spatial", spatial_frames),
                (
                    "local_matched",
                    local_frames(net, local_cfg, routes, bank, identity["seeds"]),
                ),
                (
                    "schedule",
                    (observed.assign(arr_delay_s=0.0) for _ in identity["seeds"]),
                ),
            ]:
                mean, reps = score_stream(observed, frames, identity["seeds"])
                means.append(mean.assign(variant=variant, cohort=cohort_name))
                runs.append(reps.assign(variant=variant, cohort=cohort_name))
            coverage = pd.DataFrame({"route_id": routes})
            coverage["n_gps"] = (
                coverage.route_id.map(observed.route_id.value_counts())
                .fillna(0)
                .astype(int)
            )
            coverage["n_planned"] = (
                coverage.route_id.map(
                    net.stop_times.trip_id.map(net.trips.route_id).value_counts()
                )
                .fillna(0)
                .astype(int)
            )
            write_partition(
                output,
                day,
                {
                    "mean-forecast.parquet": pd.concat(means, ignore_index=True),
                    "replications.parquet": pd.concat(runs, ignore_index=True),
                    "coverage.parquet": coverage,
                },
            )
            logger.info("%s: %s przyjazdów, trzy warianty", day, len(observed))
        atomic_write_bytes(
            output / "progress.json",
            (
                json.dumps(
                    {
                        "status": "complete",
                        "completed_days": len(dates),
                        "planned_days": len(dates),
                    },
                    indent=2,
                )
                + "\n"
            ).encode(),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--spatial", type=Path, default=ROOT / "configs/final/v1/spatial"
    )
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.spatial.resolve(),
        args.decision.resolve(),
        args.out or args.root / "comparison-spatial-test",
    )
