"""Eksportuje trzy warianty tego samego powtórzenia pilotażu do Unity."""

import argparse
import json
import shutil
import tempfile
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
from city_disruptions import load_inputs, prepare_cases
from reserve_bus import DECISION, DEFAULT_REACTION_MIN, ORIGIN, _measure, _services

from krakbus.scenarios.shocks import apply_shocks
from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.viz.des_replay import build_positions, write_replay

VARIANTS = {
    "control": "Bez rezerwy",
    "delay": "Rezerwa według opóźnienia",
    "gap": "Rezerwa według przerwy",
}
RESERVE_ID = "rezerwa"
DEMO_DIR = "m6_reserve_bus"


def _export(root, static, pilot, output, protocol_path):
    net, model, network, _, hashes = load_inputs(root, static)
    summary = json.loads((pilot / "summary.json").read_text())
    example = summary["example"]
    if summary["inputs"] != hashes or summary["day"] != net.service_date:
        raise ValueError("Wyniki pilotażu pochodzą z innych danych")
    if summary.get("reaction_minutes", DEFAULT_REACTION_MIN) != DEFAULT_REACTION_MIN:
        raise ValueError("Pokaz wymaga wariantu 2 min")
    seed = example["seed"]
    pairs = pd.read_csv(pilot / "pairs.csv", dtype={"route": str})
    pairs = pairs.loc[pairs.seed.eq(seed)].set_index("policy")
    if pairs.loc["delay", "route"] != "300" or pairs.loc["gap", "route"] != "124":
        raise ValueError("Pokaz wymaga decyzji na linie 300 i 124")
    protocol = json.loads(protocol_path.read_text())
    if protocol["inputs_sha256"] != hashes:
        raise ValueError("Niezgodne dane protokołu miejskiego")
    location = next(loc for loc in protocol["locations"] if loc["id"] == "P1")
    _, shock, direct, _, _ = next(prepare_cases(net, [location]))
    services = _services(net, direct)
    selected = np.arange(len(net.trips))
    noise = apply_shocks(draw_noise(net, model, seed), net, model, (shock,))
    delays = run_chronological(net, selected, noise, model, {})
    pair = f"reserve-bus-{net.service_date}-s{seed}"
    events = to_events(net, selected, delays, pair, seed)
    starts = net.trips.row_start.to_numpy()
    dep = net.stop_times.dep_s.to_numpy() + delays
    regular = {
        route: np.sort(dep[starts[positions]]) for route, positions in services.items()
    }
    start, end = DECISION - 600, DECISION + 55 * 60
    launch = DECISION + DEFAULT_REACTION_MIN * 60
    epoch = net.day_start

    # Bierzemy pełne kursy przecinające okno, a próbki przycinamy po eksporcie.
    trips = np.concatenate(list(services.values()))
    ends = starts + net.trips.n_rows.to_numpy() - 1
    trips = trips[(dep[starts[trips]] <= end) & (dep[ends[trips]] >= start)]
    base = events.loc[events.trip_id.isin(net.trips.index[trips])]
    demo = {"stopId": ORIGIN, "reserveId": RESERVE_ID, "scenarios": []}
    bounds = None
    shutil.copyfile(root / "replay-v1/network.json", output / "network.json")
    for name, title in VARIANTS.items():
        route = None if name == "control" else pairs.loc[name, "route"]
        if route is not None:
            title = f"{title} - linia {route}"
        worst = _measure(regular, route, launch)["worst_gap_s"]
        np.testing.assert_allclose(
            worst, pairs.loc[name, "worst_gap_s"], atol=1e-6, rtol=0
        )
        rows = base
        if route is not None:
            reserve = events.loc[
                events.trip_id.eq(pairs.loc[name, "reserve_trip"])
            ].copy()
            if reserve.empty or not reserve.route_id.astype(str).eq(route).all():
                raise ValueError("Brak kursu wzorcowego rezerwy")
            # Rezerwa jedzie zgodnie z rozkładowymi czasami kursu wzorcowego.
            departure = reserve.dep_s.iloc[0]
            reserve["arr_ts"] = (
                epoch + launch + reserve.arr_s.clip(lower=departure) - departure
            )
            reserve["dep_ts"] = epoch + launch + reserve.dep_s - departure
            reserve[["arr_delay_s", "dep_delay_s"]] = 0.0
            reserve["vehicle_id"] = RESERVE_ID
            reserve["trip_id"] = RESERVE_ID
            rows = pd.concat([base, reserve], ignore_index=True)
        run = {
            "run_id": f"{pair}-{name}",
            "service_date": net.service_date,
            "seed": seed,
            "scenario_pair_id": pair,
            "scenario_name": title,
            "model_variant": model.variant,
            "model": asdict(model),
        }
        positions, meta = build_positions(rows, network, run)
        positions = positions.loc[positions.t.between(epoch + start, epoch + end)]
        reserve_rows = positions.loc[positions.vehicle_id.eq(RESERVE_ID)]
        if route is not None and (
            not reserve_rows.visible.any()
            or not np.isclose(reserve_rows.t.min(), epoch + launch, atol=1e-6, rtol=0)
        ):
            raise ValueError("Trajektoria rezerwy nie zaczyna się w chwili odjazdu")
        limits = float(positions.t.min()), float(positions.t.max())
        if bounds is not None and limits != bounds:
            raise ValueError("Warianty mają różne granice zegara")
        bounds = limits
        meta.update(
            t_min=limits[0],
            t_max=limits[1],
            rows=len(positions),
            vehicles=int(positions.vehicle_id.nunique()),
        )
        write_replay(positions, meta, output, name)
        demo["scenarios"].append(
            {
                "file": f"{DEMO_DIR}/{name}.jsonl",
                "worstGapSeconds": round(worst),
                "lines": [
                    {
                        "route": line,
                        "departures": sorted(
                            [
                                float(epoch + t)
                                for t in times
                                if start - 1800 <= t <= end
                            ]
                            + ([float(epoch + launch)] if line == route else [])
                        ),
                    }
                    for line, times in regular.items()
                ],
            }
        )
    (output / "departures.json").write_text(json.dumps(demo, indent=2) + "\n")


def main():
    """Publikuje pełną paczkę w nowym katalogu m6_reserve_bus."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=Path("data/processed/m6-20261107-v1")
    )
    parser.add_argument("--static", type=Path, default=Path("data/raw_A/static"))
    parser.add_argument("--pilot", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument(
        "--protocol",
        type=Path,
        default=Path("configs/experiments/city-20261107/disruptions.json"),
    )
    args = parser.parse_args()
    if args.out.name != DEMO_DIR or args.out.exists():
        parser.error(f"--out musi wskazywać nowy katalog {DEMO_DIR}")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=args.out.parent) as temporary:
        bundle = Path(temporary) / DEMO_DIR
        bundle.mkdir()
        _export(args.root, args.static, args.pilot, bundle, args.protocol)
        bundle.rename(args.out)


if __name__ == "__main__":
    main()
