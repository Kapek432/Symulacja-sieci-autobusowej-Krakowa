"""Odtwarza pełne doby TEST i mierzy wrażliwość skutków utrudnień na wspólne tło."""

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import yaml
from extended_test_inputs import build_network, evaluation_index, source_lineage
from run_final_disruptions import DOSES, metrics, prepare_cases

from krakbus.calib.context import CalibrationContext
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.sim.chronological import run_chronological
from krakbus.sim.model import base_increments, loop_departure, trip_l_min
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise

PUBLIC = ROOT / "docs/benchmarks/final-v1"
ARCHIVE = ROOT / "data/processed/final-v1-extended-test"


def _gps(root, day, net, model):
    part = root / "gps-propagation-test/partitions" / day
    verify_snapshot(part)
    sources = json.loads((PUBLIC / "propagation-test-sources.json").read_text())
    if sha256(part / "snapshot.json") != sources["partitions"][day]:
        raise ValueError(f"Niezgodny zbiór par GPS dla {day}")
    links = pd.read_parquet(part / "links.parquet")
    same = links.vehicle_status.eq("same")
    gap = links.reserve_s + links.dep_delay_s - links.end_delay_s
    pairs = links.loc[same & gap.ge(0)].copy()
    audit = pd.read_csv(PUBLIC / "propagation-test-audit.csv").set_index("day").loc[day]
    np.testing.assert_equal(
        [same.sum(), len(pairs)], [audit.n_same_vehicle, audit.n_chronological_vehicle]
    )
    current = net.trips.loc[pairs.trip_id]
    previous = net.trips.loc[pairs.prev_trip]
    np.testing.assert_array_equal(current.prev_trip, pairs.prev_trip)
    np.testing.assert_array_equal(current.layover_in_s, pairs.reserve_s)
    np.testing.assert_array_equal(current.route_id, pairs.route_id)
    first = current.row_start.to_numpy(int)
    last = (previous.row_start + previous.n_rows - 1).to_numpy(int)
    np.testing.assert_array_equal(
        net.stop_times.stop_sequence.iloc[last], pairs.prev_sequence
    )
    np.testing.assert_array_equal(
        net.stop_times.stop_sequence.iloc[first], pairs.stop_sequence
    )
    pairs["minimum"] = trip_l_min(net, model)[
        net.trips.index.get_indexer(pairs.trip_id)
    ]
    pairs["tail"] = pairs.route_id.map(
        {
            r: NormalDist().cdf((p.loop.delta_mean_s - 120) / p.loop.delta_sd_s)
            for r, p in model.routes.items()
        }
    )
    if pairs["tail"].isna().any():
        raise ValueError("Brak parametrów linii")
    return pairs, last, first


def _extra(raw_s, dose_s):
    """Przyrost czasu jazdy [s] po ograniczeniu obu przejazdów do minimum 1 s."""
    return np.maximum(1, raw_s + dose_s) - np.maximum(1, raw_s)


def _impact(case, base, raw, arr, first, last, slack):
    """Liczy zmiany względem kontroli tylko w osiągalnych kursach przy gamma=0."""
    loc, dose, trips, rows = case
    direct = downstream = 0
    after = metrics.END
    carry = {}
    extra = _extra(raw[rows], dose)
    for p, prev, start, stop in trips:
        # Zapas do chwili bazowego odjazdu pochłania zmianę z poprzednika.
        shift = max(0.0, carry.get(prev, 0.0) - slack[p])
        effect = np.full(last[p] - first[p] + 1, shift)
        for i in range(start, stop):
            effect[rows[i] - first[p] + 1 :] += extra[i]
        carry[p] = effect[-1]
        hit = effect >= metrics.THRESHOLD_S - metrics.TOL
        # Przy stałym postoju i gamma=0 wpływ dodatniej dawki w kursie może tylko rosnąć.
        if hit[-1]:
            direct += int(stop > start)
            downstream += int(stop == start)
            selection = slice(first[p], last[p] + 1)
            after = max(after, (arr[selection] + base[selection] + effect)[hit].max())
    return {
        "id": loc,
        "dose_s": dose,
        "direct_trips": direct,
        "downstream_trips": downstream,
        "last_impact_after_end_s": after - metrics.END,
    }


def _day(root, net, seeds, locations, output):
    day = net.service_date
    cfg, _ = ModelRegistry.load(root / "selected-model/models").resolve(
        sorted(net.trips.route_id.unique())
    )
    model = cfg.model
    if not model.not_before_schedule or model.gamma != 0 or model.min_travel_s != 1:
        raise ValueError("Wymagany zamrożony pełny DES")
    pairs, ends, starts = _gps(root, day, net, model)
    selected = select_trips(net, None)
    first = net.trips.row_start.to_numpy(int)
    last = first + net.trips.n_rows.to_numpy(int) - 1
    prev = net.trips.index.get_indexer(net.trips.prev_trip)
    arr = net.stop_times.arr_s.to_numpy(float)
    travel = net.stop_times.t_s.to_numpy(float)
    lays = net.trips.layover_in_s.to_numpy(float)
    minimum = trip_l_min(net, model)
    cases = []
    for loc, shock, _, reached, mask in prepare_cases(net, locations, DOSES):
        rows = np.flatnonzero(mask)
        order = np.flatnonzero(net.trips.index.isin(reached))
        if (prev[order] >= order).any():
            raise ValueError("Niewłaściwa kolejność kursów")
        trips = list(
            zip(
                order,
                prev[order],
                rows.searchsorted(first[order]),
                rows.searchsorted(last[order]),
                strict=True,
            )
        )
        cases.append((loc["id"], shock.delay_s, trips, rows))
    results = []
    n_late = np.zeros(len(pairs), int)
    n_hit = np.zeros_like(n_late)
    for seed in seeds:
        noise = draw_noise(net, model, CalibrationContext.day_seed(seed, day))
        for amplitude in (1.0, 0.5, 0.0):
            background = replace(noise, u=noise.u * amplitude)
            base = run_chronological(net, selected, background, model, {})
            if amplitude == 1:
                late = base[ends] >= 600
                n_late += late
                n_hit += late & (base[starts] >= 120)
            raw = travel + base_increments(net, background, model)
            # Zmiana u nie przesuwa okien innych kursów, bo wyznacza je rozkład.
            # Odjazd może być późniejszy od minimum obrotu z powodu rozkładu lub delta.
            slack = base[first] - loop_departure(
                base[last[prev]], lays, minimum, -np.inf
            )
            slack[prev < 0] = np.inf
            for case in cases:
                row = _impact(case, base, raw, arr, first, last, slack)
                results.append(dict(day=day, seed=seed, amplitude=amplitude, **row))
    pairs["des_late"] = n_late / len(seeds)
    pairs["des_hit"] = n_hit / len(seeds)
    pairs.to_parquet(output / f"{day}-pairs.parquet", index=False)
    pd.DataFrame(results).to_parquet(output / f"{day}-shocks.parquet", index=False)
    return day


def _run(root, output, workers):
    frozen = root / "selected-model"
    decision = yaml.safe_load(
        (ROOT / "configs/final/v1/selected-model.yaml").read_text()
    )
    for directory, key in [
        (frozen, "selected_model_snapshot_sha256"),
        (frozen / "models", "registry_sha256"),
    ]:
        verify_snapshot(directory)
        if sha256(directory / "snapshot.json") != decision[key]:
            raise ValueError(f"Niezgodna migawka {directory}")
    selection = json.loads((frozen / "selection-run.json").read_text())["identity"]
    source_lineage(root, selection)
    days = verify_snapshot(root / "cohort-inputs")["metadata"]["cohorts"]["test"]
    verify_snapshot(root / "raw-inputs")
    seeds = decision["seeds"]
    if len(days) != 10 or seeds != list(range(60101, 60131)):
        raise ValueError("Niezgodne doby lub ziarna")
    locations = json.loads(
        (ROOT / "configs/experiments/scheduled-start-v2/disruptions.json").read_text()
    )["locations"]
    index = evaluation_index(root)
    output.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as pool:
        futures = [
            pool.submit(
                _day,
                root,
                build_network(index, day, "Europe/Warsaw"),
                seeds,
                locations,
                output,
            )
            for day in days
        ]
        for job in futures:
            print(job.result(), flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ARCHIVE)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    _run(args.root, args.output, args.workers)
