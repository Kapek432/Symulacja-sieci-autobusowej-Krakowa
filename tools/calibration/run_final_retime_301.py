"""Porównuje przesunięcia kursów 301 przy stałej liczbie kursów i obiegach."""

import argparse
import json
import logging
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.sim.chronological import run_chronological
from krakbus.sim.model import trip_l_min
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)
from tools.calibration.extended_test_inputs import (
    build_network,
    evaluation_index,
    source_lineage,
)

logger = logging.getLogger(__name__)
WINDOW_S = (15 * 3600, 19 * 3600)
MAX_SHIFTS_MIN = (0, 2, 5)
TURNAROUND_FLOOR_S = 300
STEP_S = 60


def _departures(net):
    trips = net.trips
    first = trips.row_start.to_numpy(int)
    last = first + trips.n_rows.to_numpy(int) - 1
    stops = net.stop_times.stop_id.to_numpy()
    route = trips.assign(
        position=np.arange(len(trips)), origin=stops[first], terminal=stops[last]
    ).loc[trips.route_id.eq("301")]
    return {
        key: group.position.to_numpy()
        for key, group in route.sort_values("start_s", kind="stable").groupby(
            ["direction_id", "origin", "terminal"]
        )
        if group.start_s.between(*WINDOW_S, inclusive="left").any()
    }


def _previous_next(net):
    previous = net.trips.index.get_indexer(net.trips.prev_trip)
    following = np.full(len(previous), -1)
    rows = np.flatnonzero(previous >= 0)
    following[previous[rows]] = rows
    return previous, following


def _plan_shifts(net, model, departures, max_shift_s):
    shifts = np.zeros(len(net.trips))
    if not max_shift_s:
        return shifts, 0

    trips = net.trips
    previous, following = _previous_next(net)
    first = trips.row_start.to_numpy(int)
    last = first + trips.n_rows.to_numpy(int) - 1
    stops = net.stop_times.stop_id.to_numpy()
    start = trips.start_s.to_numpy(float)
    layover = trips.layover_in_s.to_numpy(float)
    minimum = np.minimum(
        layover, np.maximum(TURNAROUND_FLOOR_S, trip_l_min(net, model))
    )
    candidates = []
    for positions in departures.values():
        for left, trip, right in zip(positions, positions[1:], positions[2:]):
            parent, successor = previous[trip], following[trip]
            if (
                parent < 0
                or successor < 0
                or not WINDOW_S[0] <= start[trip] < WINDOW_S[1]
            ):
                continue
            if (
                stops[last[parent]] != stops[first[trip]]
                or stops[last[trip]] != stops[first[successor]]
            ):
                continue
            candidates.append((left, trip, right, parent, successor))

    # Skrócenie długich odstępów kosztem krótkich obniża sumę ich kwadratów.
    # Aktualizujemy wyłącznie dwa sąsiednie odstępy, więc każda zmiana poprawia
    # całe kryterium i skończona siatka minut wyklucza cykl.
    while True:
        changed = False
        for left, trip, right, parent, successor in candidates:
            before = start[trip] + shifts[trip] - start[left] - shifts[left]
            after = start[right] + shifts[right] - start[trip] - shifts[trip]
            step = STEP_S if after > before else -STEP_S
            if abs(after - before) <= STEP_S:
                continue
            shift = shifts[trip] + step
            if (
                abs(shift) <= max_shift_s
                and layover[trip] + shift - shifts[parent] >= minimum[trip]
                and layover[successor] + shifts[successor] - shift >= minimum[successor]
            ):
                shifts[trip] = shift
                changed = True
        if not changed:
            return shifts, len(candidates)


def _retime(net, shifts, model):
    trips, stops = net.trips.copy(), net.stop_times.copy()
    trips["start_s"] += shifts
    trips["end_s"] += shifts
    event_shift = np.repeat(shifts, trips.n_rows)
    stops["arr_s"] += event_shift
    stops["dep_s"] += event_shift
    trips["layover_in_s"] = trips.start_s - trips.prev_trip.map(trips.end_s)

    previous, following = _previous_next(net)
    original = net.trips.layover_in_s.to_numpy()
    minimum = np.minimum(
        original, np.maximum(TURNAROUND_FLOOR_S, trip_l_min(net, model))
    )
    if (
        shifts[(previous < 0) | (following < 0)].any()
        or (trips.layover_in_s.to_numpy() < minimum).any()
        or (shifts[net.trips.route_id.ne("301").to_numpy()] != 0).any()
    ):
        raise ValueError("Korekta narusza obiegi, zapas albo zakres linii 301")
    return replace(net, trips=trips, stop_times=stops)


def _wait_metrics(departures):
    times = np.sort(departures)
    beginning, end = WINDOW_S
    if times[0] > beginning or times[-1] < end:
        raise ValueError("Przebieg nie obejmuje obu brzegów okna 15:00-19:00")
    first, second = times[:-1], times[1:]
    left, right = np.maximum(first, beginning), np.minimum(second, end)
    observed = right > left
    duration = (right - left)[observed]
    remaining = second[observed] - left[observed]
    # Całka czasu do kolejnego odjazdu dla równomiernych chwil przyjścia,
    # z uwzględnieniem części odstępów na początku i końcu badanego okna.
    return {
        "wait_s": float(
            np.sum(duration * (remaining - duration / 2)) / (end - beginning)
        ),
        "gap_p90_s": float(np.quantile((second - first)[observed], 0.90)),
        "gap_max_s": float((second - first)[observed].max()),
    }


def _settings(root):
    decision = yaml.safe_load(
        (ROOT / "configs/final/v1/selected-model.yaml").read_text()
    )
    selected = root / "selected-model"
    verify_snapshot(selected)
    registry = selected / "models"
    verify_snapshot(registry)
    if (
        decision["chosen_des_variant"] != "m3"
        or sha256(selected / "snapshot.json")
        != decision["selected_model_snapshot_sha256"]
        or sha256(registry / "snapshot.json") != decision["registry_sha256"]
    ):
        raise ValueError("Inny model niż zamrożony po SELECT")
    selection = json.loads((selected / "selection-run.json").read_text())["identity"]
    raw = root / "raw-inputs"
    manifest = json.loads((raw / "snapshot.json").read_text())
    if any(
        sha256(raw / name) != digest
        for name, digest in manifest["files"].items()
        if name.startswith("static/")
    ):
        raise ValueError("Inne archiwa GTFS niż przypisane do TEST")
    cohort = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]
    return (
        cohort["test"],
        decision["seeds"],
        ModelRegistry.load(registry),
        {
            **source_lineage(root, selection),
            "model": decision["selected_model_snapshot_sha256"],
        },
    )


def _run_day(output, index, registry, day, seeds):
    pending = [
        seed for seed in seeds if not completed_partition(output, f"{day}-s{seed}")
    ]
    if not pending:
        return
    net = build_network(index, day, "Europe/Warsaw")
    cfg, _ = registry.resolve(sorted(net.trips.route_id.unique()))
    model = cfg.model
    positions = _departures(net)
    if len(positions) != 2:
        raise ValueError(
            f"Oczekiwano dwóch relacji 301 w oknie dla {day}: {positions.keys()}"
        )
    eligibility = net.trips.route_id.eq("301") & net.trips.start_s.between(
        *WINDOW_S,
        inclusive="left",
    )
    variants = {}
    plans = []
    for cap in MAX_SHIFTS_MIN:
        shifts, candidates = _plan_shifts(net, model, positions, cap * 60)
        variant = _retime(net, shifts, model)
        variants[cap] = variant
        for (direction, origin, terminal), departures in positions.items():
            plans.append(
                {
                    "cap_min": cap,
                    "direction": direction,
                    "origin": origin,
                    "terminal": terminal,
                    "n_trips": int(eligibility.iloc[departures].sum()),
                    "moved": int(np.count_nonzero(shifts[departures])),
                    "max_shift_s": float(np.abs(shifts[departures]).max()),
                    "eligible_whole_route": candidates,
                    **_wait_metrics(variant.trips.start_s.to_numpy()[departures]),
                }
            )
    plan_key = f"plans-{day}"
    if not completed_partition(output, plan_key):
        write_partition(output, plan_key, {"plans.parquet": pd.DataFrame(plans)})
    selected = select_trips(net, None)
    first = net.trips.row_start.to_numpy(int)
    affected_blocks = net.trips.loc[
        net.trips.start_s.ne(variants[max(MAX_SHIFTS_MIN)].trips.start_s)
        | net.trips.start_s.ne(variants[2].trips.start_s),
        "block_key",
    ]
    independent = np.repeat(
        ~net.trips.block_key.isin(affected_blocks), net.trips.n_rows
    )
    for seed in pending:
        noise = draw_noise(net, model, CalibrationContext.day_seed(seed, day))
        rows = []
        for cap, variant in variants.items():
            delay = run_chronological(variant, selected, noise, model, {})
            if cap == 0:
                control = delay
            else:
                np.testing.assert_allclose(
                    delay[independent], control[independent], atol=1e-6, rtol=0
                )
            departures = variant.stop_times.dep_s.to_numpy()[first] + delay[first]
            for (direction, origin, terminal), group in positions.items():
                window = group[eligibility.iloc[group].to_numpy()]
                rows.append(
                    {
                        "cap_min": cap,
                        "direction": direction,
                        "origin": origin,
                        "terminal": terminal,
                        **_wait_metrics(departures[group]),
                        "starts_late_five_pct": float(
                            100 * (delay[first[window]] > 300).mean()
                        ),
                    }
                )
        write_partition(
            output, f"{day}-s{seed}", {"metrics.parquet": pd.DataFrame(rows)}
        )
    logger.info("%s: %d przebiegów sparowanych", day, len(pending))


def main():
    """Uruchamia wznawialne porównanie na zadanej liczbie zamrożonych ziaren."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/final-v1-extended-test"
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replications", type=int, default=10)
    args = parser.parse_args()
    setup_logging()
    days, seeds, registry, sources = _settings(args.root)
    if not 1 <= args.replications <= len(seeds):
        parser.error("Liczba powtórzeń poza zakresem zamrożonej listy")
    seeds = seeds[: args.replications]
    identity = {
        **sources,
        "days": days,
        "seeds": seeds,
        "window_s": WINDOW_S,
        "caps_min": MAX_SHIFTS_MIN,
        "turnaround_floor_s": TURNAROUND_FLOOR_S,
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                str(Path(__file__).resolve().relative_to(ROOT)),
                "tools/calibration/extended_test_inputs.py",
            ),
        ),
    }
    with exclusive_run(args.output):
        open_run(args.output, identity, resume=True)
        index = evaluation_index(args.root)
        for day in days:
            _run_day(args.output, index, registry, day, seeds)


if __name__ == "__main__":
    main()
