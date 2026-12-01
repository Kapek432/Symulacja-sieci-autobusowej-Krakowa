"""Ocena zamrożonego pilotażu 301 na późniejszych dniach i nowych ziarnach."""

import json
from dataclasses import replace

import numpy as np
import pandas as pd
import yaml
from tail_301 import PROTOCOL, _forecast, _identity, complete_blocks, logger
from tail_301_fast import project_blocks, projected_forecast

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256
from krakbus.config import ROOT, load_config
from krakbus.logger import setup_logging
from krakbus.sim.noise import draw_noise
from krakbus.sim.params import load_sim_config
from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    runtime_fingerprint,
    write_partition,
)


def evaluate(protocol):
    """Ocena sparowana bez obcinania losowań, z kontrolą pełnych obiegów."""
    from evaluate_shared_ablation import _read_day
    from starts_301 import _matched, _support

    identity = _identity(protocol)
    root = ROOT / protocol["output"]
    stored = json.loads((root / "run.json").read_text())
    if stored["identity"] != identity:
        raise ValueError("Zmieniony kod albo protokół po dopasowaniu")
    selection = json.loads((root / "selection.json").read_text())
    candidate = ROOT / selection["candidate"]
    if sha256(candidate) != selection["candidate_sha256"]:
        raise ValueError("Zmieniony wybrany model")
    eval_path = ROOT / protocol["evaluation_protocol"]
    sources = json.loads(eval_path.read_text())
    output = root / "evaluation"
    identity = {
        **identity,
        "evaluation_protocol_sha256": sha256(eval_path),
        "selection_sha256": sha256(root / "selection.json"),
        "runtime": runtime_fingerprint(
            ROOT,
            extra_files=(
                "tools/network_experiments/tail_301.py",
                "tools/network_experiments/evaluate_tail_301.py",
                "tools/network_experiments/tail_301_fast.py",
                "tools/network_experiments/evaluate_shared_ablation.py",
                "tools/network_experiments/starts_301.py",
                "tools/network_experiments/pilot_301.py",
            ),
        ),
    }
    open_run(output, identity, resume=output.exists())
    registry = ModelRegistry.load(ROOT / protocol["reference_registry"])
    route = protocol["route"]
    local = load_sim_config(candidate).model.routes[route]
    if local.eta.df < protocol["minimum_df"]:
        raise ValueError("Kandydat nie spełnia granicy df")
    for day, source in sources["days"].items():
        seeds = list(sources["seeds"])
        if day == protocol["stress_day"]:
            seeds += list(
                range(
                    protocol["stress_seeds"]["start"], protocol["stress_seeds"]["stop"]
                )
            )
        if all(completed_partition(output, f"{day}-s{seed}") for seed in seeds):
            continue
        net, plan, raw = _read_day(
            load_config().data.raw_dir / "static",
            ROOT / "data/processed/m6-20261107-v1",
            day,
            source,
        )
        starts, arrivals = _support(net, plan, raw)
        config, _ = registry.resolve(sorted(net.trips.route_id.unique()))
        reference = config.model
        models = {
            "current": reference,
            "tail_df5": replace(reference, routes={**reference.routes, route: local}),
        }
        selected = complete_blocks(net, reference, route)
        projected, positions = project_blocks(net, selected)
        route_rows = net.stop_times.trip_id.map(net.trips.route_id).eq(route).to_numpy()
        active = route_rows & net.stop_times.seg_id.ge(0).to_numpy()
        check_rows = np.flatnonzero(route_rows)
        # Sprawdzenie na rzeczywistych danych poprzedza zapis wyników danej doby.
        for seed in protocol["equivalence_seeds"]:
            for model in models.values():
                noise = draw_noise(net, model, seed)
                small, _ = projected_forecast(net, projected, positions, model, seed)
                full = _forecast(net, model, noise, np.arange(len(net.trips)))
                np.testing.assert_allclose(
                    small[check_rows], full[check_rows], rtol=0, atol=1e-6
                )
        logger.info(
            "%s: pełne obiegi zgodne z całą siecią; %d kursów", day, len(selected)
        )
        for i, seed in enumerate(seeds):
            key = f"{day}-s{seed}"
            if completed_partition(output, key):
                continue
            rows = []
            for name, model in models.items():
                delay, eta_all = projected_forecast(
                    net, projected, positions, model, seed
                )
                if not np.isfinite(delay[check_rows]).all():
                    raise ValueError("Niepełna prognoza 301")
                eta = eta_all[active[positions]]
                error = (
                    delay[arrivals.row.to_numpy(int)] - arrivals.arr_delay_s.to_numpy()
                )
                rows.append(
                    {
                        "day": day,
                        "seed": seed,
                        "variant": name,
                        "cohort": "stress"
                        if seed >= protocol["stress_seeds"]["start"]
                        else "original30",
                        **_matched(delay, starts, arrivals),
                        "arrival_rmse_s": float(np.sqrt(np.mean(error**2))),
                        "max_eta_s": float(eta.max()),
                        "n_innovations": len(eta),
                        **{
                            f"eta_gt_{t}s": int((eta > t).sum())
                            for t in protocol["positive_innovation_thresholds_s"]
                        },
                        "max_arrival_delay_s": float(delay[check_rows].max()),
                        "schedule_arrival_mae_s": float(
                            np.abs(arrivals.arr_delay_s).mean()
                        ),
                        "schedule_arrival_rmse_s": float(
                            np.sqrt(np.mean(arrivals.arr_delay_s**2))
                        ),
                    }
                )
            write_partition(output, key, {"scores.parquet": pd.DataFrame(rows)})
            if (i + 1) % 50 == 0:
                logger.info("%s: %d/%d par", day, i + 1, len(seeds))
        logger.info("%s: zakończone %d par", day, len(seeds))


if __name__ == "__main__":
    setup_logging()
    evaluate(yaml.safe_load(PROTOCOL.read_text()))
