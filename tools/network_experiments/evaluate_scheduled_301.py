"""Ocenia zapas w obiegach 301 z aktualnymi parametrami tej linii."""

import json
from dataclasses import replace

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT, load_config
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.noise import draw_noise
from krakbus.sim.params import _route
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)

PARAMETERS = ROOT / "configs/experiments/301.yaml"
OUTPUT = ROOT / "data/processed/301-current-v2"


def active_model(model, raw):
    """Stosuje aktualne parametry 301, zachowując wspólne składniki i inne linie."""
    if raw["route_id"] != "301" or raw["schema_version"] != 1:
        raise ValueError("Niezgodne parametry linii 301")
    return replace(
        model, routes={**model.routes, "301": _route(raw["params"], model.periods)}
    )


def main():
    from evaluate_scheduled_refit import final_registry
    from evaluate_shared_ablation import _read_day
    from pilot_301 import _resources, _score
    from starts_301 import _matched, _reserve, _support
    from tail_301 import complete_blocks
    from tail_301_fast import project_blocks

    registry_path, _ = final_registry(ROOT / "data/processed/scheduled-start-refit-v1")
    registry = ModelRegistry.load(registry_path)
    raw_model = yaml.safe_load(PARAMETERS.read_text())
    if raw_model["provenance"]["model_hashes"] != registry.hashes:
        raise ValueError("Zmienione warstwy wspólne modelu 301")
    original = ROOT / "configs/experiments/starts-301.json"
    protocol = json.loads(original.read_text())
    if (
        sha256(ROOT / "docs/benchmarks/gps-delay-segments.csv")
        != protocol["ranking_sha256"]
    ):
        raise ValueError("Zmieniony wybór linii z danych GPS")
    contract = {
        "reference_protocol_sha256": sha256(original),
        "registry_sha256": sha256(registry_path / "snapshot.json"),
        "route_parameters": str(PARAMETERS.relative_to(ROOT)),
        "route_parameters_sha256": sha256(PARAMETERS),
        "variants": ["baseline", "reserve2", "reserve5", "reserve8"],
        "model_revision": "scheduled-start-301-df5",
        "days": protocol["days"],
        "seeds": protocol["seeds"],
        "window_s": protocol["window_s"],
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/network_experiments/evaluate_scheduled_301.py",
                "tools/network_experiments/starts_301.py",
                "tools/network_experiments/pilot_301.py",
                "tools/network_experiments/evaluate_shared_ablation.py",
                "tools/network_experiments/tail_301.py",
                "tools/network_experiments/tail_301_fast.py",
            ),
        ),
    }
    open_run(OUTPUT, contract, resume=OUTPUT.exists())
    for day, source in protocol["days"].items():
        if all(
            completed_partition(OUTPUT, f"{day}-s{seed}") for seed in protocol["seeds"]
        ):
            continue
        net, plan, raw = _read_day(
            load_config().data.raw_dir / "static",
            ROOT / "data/processed/m6-20261107-v1",
            day,
            source,
        )
        config, _ = registry.resolve(sorted(net.trips.route_id.unique()))
        model = active_model(config.model, raw_model)
        if not model.not_before_schedule or model.min_travel_s != 1:
            raise ValueError("Wymagana aktualna reguła startu i minimum jazdy")
        selected = complete_blocks(net, model, "301")
        projected, positions = project_blocks(net, selected)
        trip_positions = net.trips.index.get_indexer(projected.trips.index)
        starts, arrivals = _support(projected, plan, raw)
        full = {
            "baseline": net,
            **{f"reserve{m}": _reserve(net, m, protocol) for m in [2, 5, 8]},
        }
        variants = {
            name: project_blocks(target, selected)[0] for name, target in full.items()
        }
        resources = {name: _resources(target) for name, target in full.items()}
        needed = set(projected.trips.route_id.astype(str))
        scoped = replace(
            model, routes={r: p for r, p in model.routes.items() if r in needed}
        )
        for seed in protocol["seeds"]:
            key = f"{day}-s{seed}"
            if completed_partition(OUTPUT, key):
                continue
            # Wszystkie warianty używają losowań z niezmienionej pełnej sieci.
            # Przesunięcie odjazdów zmienia tylko wybór okna u podczas symulacji.
            canonical = draw_noise(net, model if seed == 21 else scoped, seed)
            noise = replace(
                canonical,
                eta=canonical.eta[positions],
                delta=canonical.delta[trip_positions],
            )
            forecasts = {}
            for name, target in variants.items():
                chosen = np.arange(len(target.trips))
                boundary = chronological_boundary(target, chosen, noise, scoped, None)
                own = run_chronological(target, chosen, noise, scoped, boundary)
                if (
                    not np.isfinite(own).all()
                    or (own[target.trips.row_start.to_numpy(int)] < 0).any()
                ):
                    raise ValueError("Niepoprawny czas lub przedwczesny start")
                if seed == 21 and name in ["baseline", "reserve5"]:
                    entire = full[name]
                    chosen_full = np.arange(len(entire.trips))
                    edges = chronological_boundary(
                        entire, chosen_full, canonical, model, None
                    )
                    reference = run_chronological(
                        entire, chosen_full, canonical, model, edges
                    )
                    np.testing.assert_allclose(
                        own, reference[positions], atol=1e-6, rtol=0
                    )
                shift = (
                    target.stop_times.arr_s.to_numpy()
                    - projected.stop_times.arr_s.to_numpy()
                )
                forecasts[name] = (own, own + shift)
            rows = []
            for name, (own, actual) in forecasts.items():
                target = variants[name]
                mask = (
                    target.stop_times.trip_id.map(target.trips.route_id)
                    .eq("301")
                    .to_numpy(copy=True)
                )
                mask[target.trips.row_start.to_numpy(int)] = False
                rows.append(
                    {
                        "day": day,
                        "seed": seed,
                        "variant": name,
                        **_score(projected, actual, forecasts["baseline"][1]),
                        **resources[name],
                        "own_plan_late_s": float(np.maximum(own[mask], 0).mean()),
                        "early_starts": 0,
                        **(
                            _matched(actual, starts, arrivals)
                            if name == "baseline"
                            else {}
                        ),
                    }
                )
            write_partition(OUTPUT, key, {"scores.parquet": pd.DataFrame(rows)})
        print(day, "30/30 par, kontrola pełnej sieci poprawna", flush=True)


if __name__ == "__main__":
    main()
