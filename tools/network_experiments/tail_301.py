"""Dopasowuje i ocenia osobny pilotaż lżejszego ogona na linii 301."""

import argparse
import json
import logging
from copy import deepcopy
from dataclasses import asdict

import numpy as np
import yaml

from krakbus.calib.batch import _RouteContext
from krakbus.calib.fit import RouteSpace, fit_study
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.route_api import CalibrationAPI
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.sim.chronological import chronological_boundary, run_chronological
from krakbus.sim.params import load_sim_config
from krakbus.validation.artifacts import (
    open_run,
    runtime_fingerprint,
)

logger = logging.getLogger(__name__)
PROTOCOL = ROOT / "configs/experiments/tail-301.yaml"


def warm_start(config, route, minimum_df):
    """Podnosi tylko df punktu początkowego do ustalonej granicy pilotażu."""
    space = RouteSpace(route)
    values = space.values(config)
    values["eta.df"] = max(values["eta.df"], minimum_df)
    return space.apply(config, values)


def complete_blocks(net, model, route):
    """Wybiera pełne obiegi linii, zachowując pozycje pełnej sieci i poprzedników."""
    if model.gamma != 0:
        raise ValueError("Wybór obiegów wymaga gamma=0")
    blocks = net.trips.loc[net.trips.route_id.eq(route), "block_key"]
    if blocks.empty:
        raise ValueError("Brak kursów linii")
    return np.flatnonzero(net.trips.block_key.isin(blocks))


def _identity(protocol):
    for key in ("reference_registry", "training_snapshot"):
        path = ROOT / protocol[key]
        verify_snapshot(path)
        if sha256(path / "snapshot.json") != protocol[key + "_sha256"]:
            raise ValueError("Zmienione źródło " + key)
    return {
        "protocol_sha256": sha256(PROTOCOL),
        "config_sha256": sha256(ROOT / "configs/config.yaml"),
        "runtime": runtime_fingerprint(ROOT, extra_files=("tools/network_experiments/tail_301.py",)),
    }


def fit(protocol, workers):
    """Wybiera lokalny model wyłącznie na zamrożonych dniach kalibracyjnych."""
    identity = _identity(protocol)
    route = protocol["route"]
    output = ROOT / protocol["output"]
    open_run(output, identity, resume=output.exists())
    registry = ModelRegistry.load(ROOT / protocol["reference_registry"])
    config, _ = registry.resolve([route])
    initial = warm_start(config, route, protocol["minimum_df"])
    raw_settings = yaml.safe_load((ROOT / "configs/config.yaml").read_text())[
        "calibration"
    ]
    settings = deepcopy(raw_settings["fit"])
    settings.pop("default_trials")
    settings["bounds"]["eta.df"]["low"] = protocol["minimum_df"]
    settings["bounds"]["loop.delta_sd_s"]["low"] = raw_settings["sensitivity"][
        "nondegenerate_delta_sd_floor_s"
    ]
    settings["seeds"] = protocol["training_seeds"]
    rows = []
    with CalibrationAPI.from_snapshot(
        ROOT / protocol["training_snapshot"], [route], workers=workers
    ) as api:
        if sorted(api.context.networks) != sorted(protocol["training_days"]):
            raise ValueError("Zmienione dni kalibracji")
        objective = api.objective(route_id=route, settings=settings)
        for seed in protocol["sampler_seeds"]:
            own = deepcopy(settings)
            own["sampler_seed"] = seed
            target = output / f"fit-{seed}"
            result = fit_study(
                _RouteContext(api, initial, [route]),
                objective,
                own,
                {
                    **identity,
                    "sim_config": asdict(initial),
                    "selection": "training_only",
                },
                target,
                protocol["trials_per_restart"],
                resume=target.exists(),
                space=RouteSpace(route),
            )
            rows.append({"sampler_seed": seed, **result})
        winner = min(rows, key=lambda row: (row["best_value"], row["sampler_seed"]))
        candidate = output / f"fit-{winner['sampler_seed']}" / "best.yaml"
        result = {
            "restarts": rows,
            "selected_seed": winner["sampler_seed"],
            "best_value": winner["best_value"],
            "reference_training_distance": objective.distance(
                api.evaluate(config, settings["seeds"], route_id=route)
            ),
            "candidate": str(candidate.relative_to(ROOT)),
            "candidate_sha256": sha256(candidate),
            "params": asdict(load_sim_config(candidate).model.routes[route]),
        }
        (output / "selection.json").write_text(json.dumps(result, indent=2))
        logger.info("Wybrany model: %s", result)


def _forecast(net, model, noise, selected):
    boundary = chronological_boundary(net, selected, noise, model, None)
    return run_chronological(net, selected, noise, model, boundary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("fit",))
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    setup_logging()
    protocol = yaml.safe_load(PROTOCOL.read_text())
    fit(protocol, args.workers)


if __name__ == "__main__":
    main()
