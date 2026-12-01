"""Przelicza zapas 0/2/5/8 minut w obiegach 301 na końcowym modelu."""

import argparse
import importlib.util
import json
import logging
import sys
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

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)

logger = logging.getLogger(__name__)
# Korzystamy z tej samej transformacji planu co w historycznym eksperymencie.
previous_path = sys.path.copy()
try:
    sys.path.insert(0, str(ROOT / "tools/network_experiments"))
    spec = importlib.util.spec_from_file_location(
        "final_buffer_transform", ROOT / "tools/network_experiments/starts_301.py"
    )
    helper = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(helper)
finally:
    sys.path[:] = previous_path
reserve = helper._reserve


def resources(net):
    """Zwraca zajętość pojazdów od pierwszego do ostatniego kursu obiegu [h]."""
    spans = net.trips.groupby("block_key").agg(
        start=("start_s", "min"), end=("end_s", "max")
    )
    return float((spans.end - spans.start).sum() / 3600)


def score(original, target, delay, control):
    """Rozdziela spóźnienie względem własnego planu i zmianę rzeczywistego przyjazdu [s]."""
    rows = original.stop_times
    first = original.trips.row_start.to_numpy(int)
    selected = rows.trip_id.map(original.trips.route_id).eq("301").to_numpy(copy=True)
    selected[first] = False
    if not selected.any() or not np.isfinite(delay).all():
        raise ValueError("brak przyjazdów 301 lub nieokreślony przebieg")
    shift = target.stop_times.arr_s.to_numpy(float) - rows.arr_s.to_numpy(float)
    # Różnicę godzin mierzymy dla tych samych kursów i przystanków w całej dobie.
    return {
        "n_arrivals": int(selected.sum()),
        "mean_late_s": float(np.maximum(delay[selected], 0).mean()),
        "mean_late_change_s": float(
            (np.maximum(delay[selected], 0) - np.maximum(control[selected], 0)).mean()
        ),
        "over5_pct": float(100 * (delay[selected] > 300).mean()),
        "actual_arrival_change_s": float((shift + delay - control)[selected].mean()),
        "plan_arrival_shift_s": float(shift[selected].mean()),
    }


def run(root, decision_path, output):
    """Zapisuje sparowane przebiegi z jednakowymi szumami pełnej sieci."""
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
    protocol = {"window_s": [54000, 68400]}
    helpers = tuple(
        str(path.relative_to(ROOT))
        for path in (ROOT / "tools/network_experiments").glob("*.py")
    )
    identity = {
        "days": cohorts["test"],
        "seeds": decision["seeds"],
        "buffers_min": [0, 2, 5, 8],
        "window_s": protocol["window_s"],
        "model": sha256(frozen / "snapshot.json"),
        "raw": sources["raw"],
        "cohorts": sources["cohorts"],
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=helpers + (str(Path(__file__).resolve().relative_to(ROOT)),),
        ),
        "boundary": "zero",
        "day_seed": "CalibrationContext.day_seed",
        "interpretation": "paired_shifted_schedule_301_ordinary_test",
    }
    with exclusive_run(output):
        open_run(output, identity, resume=True)
        reuse_prior_days(
            root,
            output,
            identity,
            ("seeds", "model", "buffers_min", "window_s", "boundary", "day_seed"),
        )
        verify_snapshot(raw)
        index = evaluation_index(root)
        registry = ModelRegistry.load(registry_path)
        total = len(identity["days"]) * len(identity["seeds"])
        done = sum(
            completed_partition(output, f"{day}-s{seed}")
            for day in identity["days"]
            for seed in identity["seeds"]
        )

        def progress(status, **extra):
            atomic_write_bytes(
                output / "progress.json",
                (
                    json.dumps(
                        {
                            "status": status,
                            "completed_pairs": done,
                            "planned_pairs": total,
                            "variants_per_pair": 4,
                            **extra,
                        },
                        indent=2,
                    )
                    + "\n"
                ).encode(),
            )

        for day in identity["days"]:
            pending = [
                seed
                for seed in identity["seeds"]
                if not completed_partition(output, f"{day}-s{seed}")
            ]
            if not pending:
                continue
            net = build_network(index, day, "Europe/Warsaw")
            cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
            model = cfg.model
            if (
                not model.not_before_schedule
                or model.min_travel_s != 1
                or model.gamma != 0
            ):
                raise ValueError("niezgodna reguła symulacji")
            variants = {
                minutes: reserve(net, minutes, protocol)
                for minutes in identity["buffers_min"]
            }
            base_resource = resources(net)
            selected = select_trips(net, None)
            for seed in pending:
                progress("running", day=day, seed=seed)
                noise = draw_noise(net, model, CalibrationContext.day_seed(seed, day))
                results = []
                control = None
                for minutes, target in variants.items():
                    boundary = chronological_boundary(
                        target, selected, noise, model, None
                    )
                    delay = run_chronological(target, selected, noise, model, boundary)
                    if control is None:
                        control = delay
                    # Nieprzesunięte obiegi nie mogą reagować na zmiany planu 301.
                    unchanged_blocks = set(net.trips.block_key) - set(
                        net.trips.loc[net.trips.route_id.eq("301"), "block_key"]
                    )
                    unaffected = target.stop_times.trip_id.map(
                        target.trips.block_key
                    ).isin(unchanged_blocks)
                    np.testing.assert_allclose(
                        delay[unaffected], control[unaffected], atol=1e-6, rtol=0
                    )
                    results.append(
                        {
                            "day": day,
                            "seed": seed,
                            "buffer_min": minutes,
                            "occupied_hours": resources(target),
                            "extra_occupied_hours": resources(target) - base_resource,
                            **score(net, target, delay, control),
                        }
                    )
                write_partition(
                    output, f"{day}-s{seed}", {"pairs.parquet": pd.DataFrame(results)}
                )
                done += 1
                progress("running", day=day, seed=seed)
                logger.info("%s seed %s: %s/%s par", day, seed, done, total)
        if not completed_partition(output, "summary"):
            pairs = pd.concat(
                [
                    pd.read_parquet(
                        output / "partitions" / f"{day}-s{seed}" / "pairs.parquet"
                    )
                    for day in identity["days"]
                    for seed in identity["seeds"]
                ],
                ignore_index=True,
            )
            daily = (
                pairs.groupby(["day", "buffer_min"], as_index=False)
                .mean(numeric_only=True)
                .drop(columns="seed")
            )
            overall = daily.groupby("buffer_min", as_index=False).mean(
                numeric_only=True
            )
            write_partition(
                output,
                "summary",
                {
                    "pairs.parquet": pairs,
                    "daily.parquet": daily,
                    "overall.parquet": overall,
                },
            )
        progress(
            "complete",
            summary_sha256=sha256(output / "partitions/summary/snapshot.json"),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--decision", type=Path, default=ROOT / "configs/final/v1/selected-model.yaml"
    )
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    setup_logging("INFO")
    run(
        args.root.resolve(),
        args.decision.resolve(),
        args.out or args.root / "scenario-buffer-301",
    )
