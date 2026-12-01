"""Testuje trzy dawki zakłócenia i porównuje rankingi odcinków z planu."""

import argparse
import json
import tempfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from city_disruptions import (
    END,
    SEEDS,
    START,
    THRESHOLD_S,
    TOL,
    TZ,
    measure,
    prepare_cases,
)

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.model import base_increments
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

DOSES = (120, 300, 600)
EXPERIMENTS = Path("configs/experiments/city-20261107")


def _load_day(static, day, source):
    gtfs = static / source["gtfs"]
    if sha256(gtfs) != source["gtfs_sha256"]:
        raise ValueError(f"Niezgodna wersja rozkładu dla {day}")
    with tempfile.TemporaryDirectory() as directory:
        (Path(directory) / gtfs.name).symlink_to(gtfs.resolve())
        return build_network(index_schedule(load_schedule(Path(directory))), day, TZ)


def _locations_for_day(net, locations):
    rows = []
    for loc in locations:
        exp = shock_exposure(
            net, (SegmentShock(loc["from_stop"], loc["to_stop"], START, END, DOSES[0]),)
        )
        rows.append({**loc, "passages": len(exp), "routes": exp.route_id.nunique()})
    return rows


def _select(static):
    pilot = json.loads((EXPERIMENTS / "disruptions.json").read_text())
    evaluation = json.loads((EXPERIMENTS / "city-evaluation.json").read_text())
    locations = [
        {k: loc[k] for k in ("id", "from_stop", "to_stop", "from_name", "to_name")}
        for loc in pilot["locations"]
    ]
    days = {}
    for day, source in sorted(evaluation["held_out"].items(), reverse=True):
        net = _load_day(static, day, source)
        by_day = _locations_for_day(net, locations)
        print(
            day,
            [(row["id"], row["passages"], row["routes"]) for row in by_day],
            flush=True,
        )
        if any(row["routes"] < 2 for row in by_day):
            continue
        days[day] = {
            "gtfs": source["gtfs"],
            "gtfs_sha256": source["gtfs_sha256"],
            "n_trips": len(net.trips),
            "n_routes": net.trips.route_id.nunique(),
            "locations": by_day,
        }
        if len(days) == 3:
            break
    if len(days) != 3:
        raise ValueError("Brak trzech dób z obsługą sześciu odcinków")
    return {
        "window_s": [START, END],
        "doses_s": list(DOSES),
        "threshold_s": THRESHOLD_S,
        "seeds": list(SEEDS),
        "bootstrap": {"seed": 87, "resamples": 5000},
        "registry_sha256": pilot["inputs_sha256"]["registry"],
        "selection": "Trzy najnowsze doby z city-evaluation.json, z co najmniej dwiema liniami na każdym odcinku w oknie. Odcinki z disruptions.json.",
        "rankings": {
            "frequency": "Liczba planowych przejazdów odcinka w oknie.",
            "reserve": "Liczba pośrednich kursów z przyrostem >=60 s w modelu planowym: od opóźnienia końca poprzednika odejmij nieujemną przerwę, przytnij do zera i dodaj dawkę za każdy eksponowany przejazd w bieżącym kursie.",
            "evaluation": "Korelacja Spearmana z rangą średniej liczby pośrednio dotkniętych kursów DES, osobno dla każdej doby i dawki, średnie rangi przy remisie, brak wartości dla stałego rankingu.",
        },
        "days": dict(sorted(days.items())),
    }


def _plan_score(trips, direct, exposure_counts, dose, reached):
    # Kursy są uporządkowane w obrębie bloku od poprzednika do następnika.
    # W rankingu z samego rozkładu opóźnienie pozostaje stałe podczas jazdy.
    terminal_delay = {}
    for trip in trips.loc[trips.index.isin(reached)].itertuples():
        carry = max(
            0, terminal_delay.get(trip.prev_trip, 0) - max(0, trip.layover_in_s)
        )
        terminal_delay[trip.Index] = carry + dose * exposure_counts.get(trip.Index, 0)
    direct_ids = set(direct)
    return sum(
        delay >= THRESHOLD_S
        for trip, delay in terminal_delay.items()
        if trip not in direct_ids
    )


def _run_day(net, model, day, locations, output):
    selected = select_trips(net, None)
    arr = net.stop_times.arr_s.to_numpy(float)
    cases = []
    for loc, shock, direct, reached, exposure in prepare_cases(net, locations):
        counts = shock_exposure(net, (shock,)).trip_id.value_counts()
        for dose in DOSES:
            score = _plan_score(net.trips, direct, counts, dose, reached)
            cases.append(
                (loc, replace(shock, delay_s=dose), direct, reached, exposure, score)
            )

    for seed in SEEDS:
        key = f"day-{day}-s{seed}"
        if completed_partition(output, key):
            continue
        noise = draw_noise(net, model, seed)
        starts = chronological_boundary(net, selected, noise, model, None)
        base = run_chronological(net, selected, noise, model, starts)
        inc = base_increments(net, noise, model)
        rows = []
        for loc, shock, direct, reached, exposure, score in cases:
            shifted = apply_shocks(noise, net, model, (shock,))
            np.testing.assert_allclose(
                base_increments(net, shifted, model) - inc,
                shock.delay_s * exposure,
                atol=TOL,
                rtol=0,
            )
            changed = run_chronological(net, selected, shifted, model, starts)
            rows.append(
                {
                    "day": day,
                    "id": loc["id"],
                    "dose_s": shock.delay_s,
                    "seed": seed,
                    "frequency": loc["passages"],
                    "reserve": score,
                    **measure(net, arr, base, changed, direct, reached),
                }
            )
        write_partition(output, key, {"pairs.parquet": pd.DataFrame(rows)})
        if (seed + 1) % 5 == 0:
            print(f"{day}: {seed + 1}/{len(SEEDS)} replikacji", flush=True)


def main():
    """Zamraża protokół lub uruchamia pełny plan dla jednej wskazanej doby."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--static", required=True, type=Path)
    parser.add_argument("--protocol", required=True, type=Path)
    parser.add_argument("--select", action="store_true")
    parser.add_argument("--day")
    parser.add_argument("--registry", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    if args.select:
        protocol = _select(args.static)
        with args.protocol.open("x") as stream:
            json.dump(protocol, stream, indent=2, ensure_ascii=False)
            stream.write("\n")
        return
    if not (args.day and args.registry and args.out):
        parser.error("Przebieg wymaga --day, --registry i --out")
    protocol = json.loads(args.protocol.read_text())
    if (
        protocol["window_s"],
        protocol["doses_s"],
        protocol["threshold_s"],
        protocol["seeds"],
    ) != ([START, END], list(DOSES), THRESHOLD_S, list(SEEDS)):
        raise ValueError("Niezgodny protokół")
    verify_snapshot(args.registry)
    if sha256(args.registry / "snapshot.json") != protocol["registry_sha256"]:
        raise ValueError("Niezgodny rejestr modeli")
    inputs = protocol["days"][args.day]
    net = _load_day(args.static, args.day, inputs)
    if _locations_for_day(net, inputs["locations"]) != inputs["locations"]:
        raise ValueError("Niezgodna ekspozycja względem protokołu")
    cfg, _ = ModelRegistry.load(args.registry).resolve(
        sorted(net.trips.route_id.unique())
    )
    model = replace(cfg.model, min_travel_s=1.0)
    out = args.out / args.day
    open_run(
        out, {"day": args.day, "protocol_sha256": sha256(args.protocol)}, resume=True
    )
    _run_day(net, model, args.day, inputs["locations"], out)


if __name__ == "__main__":
    main()
