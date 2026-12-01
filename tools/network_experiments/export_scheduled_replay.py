"""Odtwarza miejską scenę z nowym rejestrem i tą samą geometrią rozkładu."""

import argparse
import json
import shutil
from dataclasses import asdict
from pathlib import Path

import numpy as np

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT, load_config
from krakbus.observed.manifest import atomic_write_parquet
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.network import select_trips
from krakbus.sim.noise import draw_noise
from krakbus.sim.run import to_events
from krakbus.viz.des_replay import build_positions, write_replay


def main():
    from city_disruptions import load_inputs
    from evaluate_scheduled_refit import final_registry

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root", type=Path, default=ROOT / "data/processed/scheduled-start-refit-v1"
    )
    parser.add_argument(
        "--reference", type=Path, default=ROOT / "data/processed/m6-20261107-v1"
    )
    args = parser.parse_args()
    registry, _ = final_registry(args.root)
    static = load_config().data.raw_dir / "static"
    net, _, network, _, hashes = load_inputs(args.reference, static)
    model, origins = ModelRegistry.load(registry).resolve(
        sorted(net.trips.route_id.unique())
    )
    if model.model.not_before_schedule is not True or model.model.min_travel_s != 1:
        raise ValueError("Replay wymaga nowo dopasowanego modelu z czekaniem")
    out = args.root / "replay-v1"
    if out.exists():
        raise FileExistsError(out)
    selected = select_trips(net, None)
    noise = draw_noise(net, model.model, 0)
    starts = chronological_boundary(net, selected, noise, model.model, None)
    delay = run_chronological(net, selected, noise, model.model, starts)
    if (
        not np.isfinite(delay).all()
        or (delay[net.trips.row_start.to_numpy(int)] < 0).any()
    ):
        raise ValueError("Niepoprawne czasy albo przedwczesny początek kursu")
    run_id = f"{net.service_date}_city_scheduled_start_v2_s0"
    events = to_events(net, selected, delay, run_id, 0)
    reference_run = json.loads((args.reference / "replay-v1/run.json").read_text())
    if (
        len(events) != reference_run["n_events"]
        or len(selected) != reference_run["n_trips"]
    ):
        raise ValueError("Zmieniony zakres planu względem poprzedniego pokazu")
    # Stary przebieg służy kontroli geometrii i planu; jego parametrów nie używamy.
    meta = reference_run | {
        "run_id": run_id,
        "model_variant": model.model.variant,
        "model": asdict(model.model),
        "engine": "chronological",
        "boundary": "delta",
        "n_boundary": len(starts),
        "seed": 0,
        "registry_sha256": sha256(registry / "snapshot.json"),
        "reference_sources_sha256": hashes,
        "n_route_models": sum(v == "route" for v in origins.values()),
        "n_early_starts": 0,
    }
    meta.pop("elapsed_s", None)
    meta.pop("engine_s", None)
    rows, replay = build_positions(
        events, network, meta, 90, load_config().data.timezone, 100
    )
    if replay["diagnostics"]["invalid_trips"] or replay["accepted_trips"] != len(
        selected
    ):
        raise ValueError("Replay odrzucił kursy")
    out.mkdir(parents=True)
    for name in ("events.parquet", "preview-events.parquet"):
        atomic_write_parquet(events, out / name)
    for name in ("run.json", "preview-run.json"):
        (out / name).write_text(json.dumps(meta, indent=2) + "\n")
    shutil.copyfile(args.reference / "replay-v1/network.json", out / "network.json")
    replay.update(
        network_sha256=sha256(out / "network.json"),
        events_sha256=sha256(out / "preview-events.parquet"),
        registry_sha256=meta["registry_sha256"],
        run_sha256=sha256(out / "preview-run.json"),
        parameter_fit_variant=model.model.variant,
        n_early_starts=0,
    )
    write_replay(rows, replay, out, "city-m6-replay")
    # Nazwa katalogu jest interfejsem istniejących narzędzi scenariuszy.
    # Dowiązanie wskazuje wyłącznie nowy rejestr, nie starszą kalibrację.
    alias = args.root / "scaleout-remaining-v1/registry"
    alias.parent.mkdir(exist_ok=True)
    alias.symlink_to(registry.resolve(), target_is_directory=True)
    print(
        json.dumps(
            {
                "trips": len(selected),
                "events": len(events),
                "rows": len(rows),
                "registry_sha256": meta["registry_sha256"],
                "model_variant": model.model.variant,
                "n_early_starts": 0,
            },
            indent=2,
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
