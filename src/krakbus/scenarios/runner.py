"""Atomowe pary realizacji, identyfikacja wejść i kontrolowane wznowienie."""

import json
import logging
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.interventions import apply_variant, simulate_pair
from krakbus.scenarios.protocol import replication_seeds
from krakbus.validation.artifacts import completed_partition, open_run, write_partition

logger = logging.getLogger(__name__)


def protocol_record(protocol):
    return json.loads(json.dumps(asdict(protocol), default=str, allow_nan=False))


def pair_keys(protocol):
    return [
        f"pair-{d}-{r:04d}" for d in protocol.days for r in range(protocol.replications)
    ]


def run_experiment(protocol, config: Path, output: Path, *, resume=False) -> Path:
    inputs = load_scenario_inputs(protocol, config)
    identity = {
        "protocol": protocol_record(protocol),
        "inputs": inputs.fingerprints,
        "model_origins": inputs.origins,
        "seeds": list(replication_seeds(protocol.base_seed, protocol.replications)),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src/krakbus").rglob("*.py"))
        },
        "libraries": {
            name: version(name)
            for name in ("numpy", "pandas", "pyarrow", "simpy", "PyYAML")
        },
        "tasks": pair_keys(protocol),
        "crn": "same network/order/seeds; S1 identical noise and boundary draws; parameter overrides share base draws with existing draw_noise",
    }
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "inputs"):
        write_partition(
            output,
            "inputs",
            {"plan.parquet": inputs.plan, "boundary.parquet": inputs.boundary.table},
            sources={"config.yaml": config},
        )
    for day in protocol.days:
        diagnostics = pd.concat(
            [
                apply_variant(inputs.networks[day], inputs.cfg, v, protocol.routes)[2]
                for v in protocol.variants
            ],
            ignore_index=True,
        )
        for replication in range(protocol.replications):
            key = f"pair-{day}-{replication:04d}"
            if completed_partition(output, key):
                continue
            frames = simulate_pair(inputs, protocol, day, replication)
            write_partition(
                output,
                key,
                {
                    "events.parquet": pd.concat(frames.values(), ignore_index=True),
                    "reserve.parquet": diagnostics,
                },
            )
            logger.info("ukończono %s (%s wariantów)", key, len(frames))
    return output


def read_events(output: Path) -> pd.DataFrame:
    identity = json.loads((output / "run.json").read_text())["identity"]
    frames = []
    variants = {v["name"] for v in identity["protocol"]["variants"]}
    for key in identity["tasks"]:
        if not completed_partition(output, key):
            raise ValueError(f"niekompletna para: {key}")
        table = pd.read_parquet(output / "partitions" / key / "events.parquet")
        if set(table.variant) != variants:
            raise ValueError("niekompletne warianty pary")
        frames.append(table)
    return pd.concat(frames, ignore_index=True)


def read_plan(output: Path) -> pd.DataFrame:
    verify_snapshot(output / "partitions/inputs")
    return pd.read_parquet(output / "partitions/inputs/plan.parquet")
