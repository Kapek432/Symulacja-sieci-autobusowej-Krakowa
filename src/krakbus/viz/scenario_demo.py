"""Sparowany pokaz 179: chronological-v1, bazowy i lokalne zakłócenie +120 s.

Uruchomienie: uv run python -m krakbus.viz.scenario_demo
"""

import argparse
import hashlib
import json
import logging
import time
from dataclasses import asdict
from pathlib import Path

from krakbus.config import ROOT, load_config
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.observed.events import index_schedule
from krakbus.observed.manifest import atomic_write_bytes, atomic_write_parquet
from krakbus.scenarios.protocol import SegmentShock
from krakbus.scenarios.shocks import apply_shocks, shock_exposure
from krakbus.sim.boundary import boundary_starts
from krakbus.sim.engine import run_simpy
from krakbus.sim.network import build_network, select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.params import load_sim_config
from krakbus.sim.run import _git_commit, simulate, to_events
from krakbus.viz.des_replay import build_positions, write_replay

logger = logging.getLogger(__name__)


def simulate_demo_pair(net, cfg, routes, shocks, seed):
    """Symuluje bazę i zakłócenie na wspólnych losowaniach.

    Zakłócenie zmienia wyłącznie pole u. Te same losowania i stany wejścia pozwalają
    przypisać różnicę interwencji, ale jedna para nie daje estymacji niepewności.

    Args:
        net: Sieć dnia z łańcuchami kursów.
        cfg: Konfiguracja chronological-v1.
        routes: Wybrane identyfikatory linii.
        shocks: Interwencje na skierowanych odcinkach i oknach rozkładowych.
        seed: Wspólne ziarno losowań pary.

    Returns:
        Słownik base/plus120 -> (zdarzenia, metadane) ze wspólnym scenario_pair_id.

    Raises:
        ValueError: Model nie jest chronologiczny albo nie ma eksponowanych kursów.
    """
    if cfg.model.min_travel_s is None:
        raise ValueError("pokaz wymaga chronological-v1")
    selected = select_trips(net, routes)
    exposed = shock_exposure(net, shocks)
    exposed = exposed.loc[exposed.route_id.astype(str).isin(routes)]
    if exposed.empty:
        raise ValueError("brak eksponowanych kursów pokazu")
    base, meta = simulate(net, cfg, routes, "179_demo_base", seed, "simpy", None)
    t0 = time.perf_counter()
    noise = draw_noise(net, cfg.model, seed)
    starts = boundary_starts(net, selected, noise, cfg.model, None)
    t1 = time.perf_counter()
    delay = run_simpy(
        net, selected, apply_shocks(noise, net, cfg.model, shocks), cfg.model, starts
    )
    run_id = f"{net.service_date}_179_demo_plus120_simpy_s{seed}"
    changed = to_events(net, selected, delay, run_id, seed)
    identity = {
        "model": asdict(cfg.model),
        "date": net.service_date,
        "seed": seed,
        "routes": routes,
        "shocks": [asdict(s) for s in shocks],
    }
    pair_id = hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()
    base_meta = meta | {
        "scenario_pair_id": pair_id,
        "scenario_name": "Bazowy",
        "scenario": {"shocks": [], "exposed_events": 0},
    }
    shock_meta = meta | {
        "run_id": run_id,
        "scenario_pair_id": pair_id,
        "scenario_name": "Zakłócenie +120 s",
        "scenario": {"shocks": identity["shocks"], "exposed_events": len(exposed)},
        "engine_s": round(time.perf_counter() - t1, 4),
        "elapsed_s": round(time.perf_counter() - t0, 3),
    }
    return {"base": (base, base_meta), "plus120": (changed, shock_meta)}


def main():
    """Uruchamia CLI scenario demo."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--date", default="2026-10-14")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument(
        "--model", type=Path, default=ROOT / "configs/replay/179_m3_chronological.yaml"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=ROOT / "unity/Assets/StreamingAssets/data/des_179",
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    settings = load_config()
    cfg = load_sim_config(args.model)
    # Para przebiegów demonstracyjnych korzysta z losowego warunku brzegowego.
    from dataclasses import replace

    cfg = replace(cfg, boundary="delta")
    sched = load_schedule(settings.data.raw_dir / "static")
    net = build_network(index_schedule(sched), args.date, settings.data.timezone)
    shock = SegmentShock("10560", "11248", 25200, 27000, 120)
    pair = simulate_demo_pair(net, cfg, ["179"], [shock], args.seed)
    network_path = args.output / "network.json"
    network = json.loads(network_path.read_text())
    prepared = []
    for events, meta in pair.values():
        out = settings.data.processed_dir / "sim" / meta["run_id"]
        name = meta["run_id"] + "_replay_179"
        if (
            out.exists()
            or (args.output / (name + ".jsonl")).exists()
            or (args.output / (name + ".meta.json")).exists()
        ):
            raise ValueError(
                f"przebieg już istnieje: {meta['run_id']}; użyj innego seed"
            )
        meta |= {
            "gtfs_versions": sched.versions,
            "git_commit": _git_commit(),
            "model_config_sha256": hashlib.sha256(args.model.read_bytes()).hexdigest(),
        }
        rows, replay_meta = build_positions(events, network, meta)
        if (
            replay_meta["accepted_trips"] != replay_meta["input_trips"]
            or replay_meta["diagnostics"]["missing_segments"]
        ):
            raise ValueError("niepełny eksport pokazu")
        prepared.append((events, meta, out, rows, replay_meta, name))
    for events, meta, out, rows, replay_meta, name in prepared:
        atomic_write_parquet(events, out / "events.parquet")
        atomic_write_bytes(
            out / "run.json", json.dumps(meta, indent=2, ensure_ascii=False).encode()
        )
        replay_meta |= {
            "network_sha256": hashlib.sha256(network_path.read_bytes()).hexdigest(),
            "events_sha256": hashlib.sha256(
                (out / "events.parquet").read_bytes()
            ).hexdigest(),
            "run_sha256": hashlib.sha256((out / "run.json").read_bytes()).hexdigest(),
        }
        write_replay(rows, replay_meta, args.output, name)
        logger.info(
            "%s: %d/%d kursów, %d próbek",
            meta["run_id"],
            replay_meta["accepted_trips"],
            replay_meta["input_trips"],
            len(rows),
        )


if __name__ == "__main__":
    main()
