"""Nowy lokalny fit B2 od zweryfikowanego best, bez rebootstrapu objective."""

import argparse
import tempfile
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.corridor import CorridorSpace, export_layers
from krakbus.calib.fit import exclusive_run, fit_study
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.sensitivity_design import local_bounds
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.stability import check_runtime, read_run
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.sim.params import load_sim_config


def refine(
    snapshot, source_fit, neighborhood, output, *, sampler_seed, trials, resume=False
):
    """Uruchamia osobny fit w lokalnych granicach ustalonych przez screening.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        source_fit: Katalog źródłowego dopasowania.
        neighborhood: Katalog lokalnego raportu czułości określającego nowe granice.
        output: Katalog docelowy artefaktów.
        sampler_seed: Nieujemny seed samplera optymalizacji.
        trials: Łączny budżet prób, obejmujący baseline.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.

    Returns:
        Wynik najlepszego dopasowania w lokalnym otoczeniu.

    Raises:
        ValueError: Nowy fit musi mieć osobny katalog; sampler_seed musi być nieujemną
            liczbą całkowitą; inna migawka niż w źródłowym ficie; wymagany kompletny
            lokalny raport źródłowego fitu; raport nie dotyczy źródłowego fitu;
            zmienione granice lub objective źródłowego fitu; zmieniony runtime
            otoczenia: wskazanego elementu.
    """
    if source_fit.resolve() == output.resolve():
        raise ValueError("nowy fit musi mieć osobny katalog")
    if type(sampler_seed) is not int or sampler_seed < 0:
        raise ValueError("sampler_seed musi być nieujemną liczbą całkowitą")
    with tempfile.TemporaryDirectory(prefix="krakbus-refinement-") as tmp:
        # Pin source under its lock, then release: independent jobs may share the source.
        with exclusive_run(source_fit):
            item = read_run(source_fit, Path(tmp))
            parent = item["record"]["contract"]
            check_runtime(parent)
            verify_snapshot(snapshot)
            if parent["snapshot_sha256"] != sha256(snapshot / "snapshot.json"):
                raise ValueError("inna migawka niż w źródłowym ficie")
            nmeta = verify_snapshot(neighborhood)["metadata"]
            r = nmeta["report"]
            if (
                r["status"] != "screening_complete"
                or r["scope"] != "local"
                or r["partition"] != "calib"
                or r["invalid_points"]
            ):
                raise ValueError("wymagany kompletny lokalny raport źródłowego fitu")
            source_sha = sha256(source_fit / "prepared/snapshot.json")
            best_sha = sha256(source_fit / "best.yaml")
            if (
                nmeta["fit_contract"] != parent
                or nmeta["fit_prepared_sha256"] != source_sha
                or nmeta["fit_best_sha256"] != best_sha
                or nmeta["center"] != item["params"]
            ):
                raise ValueError("raport nie dotyczy źródłowego fitu")
            for name, checksum in nmeta["code"].items():
                if name == "src/krakbus/calib/sensitivity.py":
                    continue  # later diagnostic seed overrides did not alter the solver
                path = ROOT / name
                if (
                    not path.resolve().is_relative_to((ROOT / "src").resolve())
                    or not path.is_file()
                    or sha256(path) != checksum
                ):
                    raise ValueError(f"zmieniony runtime otoczenia: {name}")
            radius = nmeta["options"]["local_radius_fraction"]
            bounds = local_bounds(
                item["record"]["settings"]["bounds"], item["params"], radius
            )
            reference = pd.read_parquet(
                neighborhood / "inputs/objective.parquet"
            ).set_index("feature")
            if nmeta["bounds"] != bounds or not item["features"].equals(reference):
                raise ValueError("zmienione granice lub objective źródłowego fitu")
            excluded = pd.read_parquet(
                source_fit / "prepared/excluded.parquet"
            ).set_index("feature")
            settings = deepcopy(item["record"]["settings"])
            settings["bounds"] = bounds
            settings["sampler_seed"] = sampler_seed
            base = item["model"]
            contract = {
                "schema_version": 1,
                "stage": CorridorSpace.stage,
                "sampler_seed_scheme": "SeedSequence[master_seed,trial_number]",
                "day_seed_scheme": parent.get(
                    "day_seed_scheme", "SeedSequence[replication_seed,YYYYMMDD]"
                ),
                "routes": parent["routes"],
                "snapshot_sha256": parent["snapshot_sha256"],
                "sim_config": asdict(base),
                "refinement": {
                    "source_prepared_sha256": source_sha,
                    "source_best_sha256": best_sha,
                    "neighborhood_sha256": sha256(neighborhood / "snapshot.json"),
                    "radius_fraction": radius,
                    "global_bounds": item["record"]["settings"]["bounds"],
                    "selection": "training_objective_only",
                    "status": "local_provisional",
                },
                "code": {
                    str(p.relative_to(ROOT)): sha256(p)
                    for p in sorted((ROOT / "src").rglob("*.py"))
                },
                "versions": {
                    "optuna": optuna.__version__,
                    "numpy": np.__version__,
                    "pandas": pd.__version__,
                },
            }
        context = CalibrationContext.load(snapshot, parent["routes"])
        context.sim_config = base
        result = fit_study(
            context,
            FrozenObjective(item["features"], excluded),
            settings,
            contract,
            output,
            trials,
            resume=resume,
            space=CorridorSpace(tuple(parent["routes"])),
        )
        export_layers(output, load_sim_config(output / "best.yaml"), parent["routes"])
        return result


def main(argv=None):
    """Uruchamia interfejs CLI: Nowy lokalny fit B2 od zweryfikowanego best, bez rebootstrapu objective.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, required=True)
    parser.add_argument("--fit", type=Path, required=True)
    parser.add_argument("--neighborhood", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--sampler-seed", type=int, required=True)
    parser.add_argument("--trials", type=int)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    options = yaml.safe_load(args.config.read_text())["calibration"]["refinement"]
    refine(
        args.snapshot,
        args.fit,
        args.neighborhood,
        args.output,
        sampler_seed=args.sampler_seed,
        trials=options["default_trials"] if args.trials is None else args.trials,
        resume=args.resume,
    )


if __name__ == "__main__":
    main()
