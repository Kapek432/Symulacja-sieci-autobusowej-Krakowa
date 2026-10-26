"""Warunkowe gamma route/stop i sweep blokowania; bez fitu na valid."""

import argparse
import json
import logging
import multiprocessing
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import exclusive_run, fit_study
from krakbus.calib.interaction_fit import GammaSpace, InteractionContext
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability import check_runtime, read_run
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.sim.interactions import InteractionPolicy
from krakbus.sim.params import load_sim_config

logger = logging.getLogger("calibrate_interactions")


def write_variant(path, model, policy):
    """Zapisuje konfigurację modelu z jawną polityką interakcji.

    Args:
        path: Ścieżka wejściowego lub chronionego artefaktu.
        model: Konfiguracja modelu symulacji.
        policy: Jawna polityka interakcji modelu.
    """
    raw = asdict(model)
    raw["periods"] = raw["model"].pop("periods")
    raw["interaction_policy"] = asdict(policy)
    atomic_write_bytes(
        path, yaml.safe_dump(json.loads(json.dumps(raw)), sort_keys=False).encode()
    )


def load_variant(path):
    """Odtwarza model i obowiązkową politykę interakcji z YAML.

    Args:
        path: Ścieżka wejściowego lub chronionego artefaktu.

    Returns:
        Para konfiguracja symulacji i polityka interakcji.

    Raises:
        ValueError: Wariant wymaga jawnej polityki interakcji.
    """
    raw = yaml.safe_load(path.read_text())
    if "interaction_policy" not in raw:
        raise ValueError("wariant wymaga jawnej polityki interakcji")
    return load_sim_config(path), InteractionPolicy(**raw["interaction_policy"])


def _initialize(base, objective, common, directory, options):
    global _state
    setup_logging()
    _state = base, objective, common, Path(directory), options


def _fit_cell(cell):
    base, objective, common, directory, options = _state
    policy = InteractionPolicy(cell["scope"], options["clearance_window_s"], 0.0)
    context = InteractionContext(base, policy)
    settings = {
        "seeds": common["seeds"],
        "sampler_seed": cell["seed"],
        "startup_trials": options["startup_trials"],
        "bounds": {"gamma": options["gamma_bounds"]},
    }
    contract = {
        **common,
        "stage": GammaSpace.stage,
        "sim_config": asdict(base.sim_config),
        "interaction_policy": asdict(policy),
        "nuisance_fixed": True,
    }
    output = directory / "jobs" / cell["id"]
    result = fit_study(
        context,
        objective,
        settings,
        contract,
        output,
        options["default_trials"],
        resume=(output / "prepared").exists(),
        space=GammaSpace(),
    )
    study = optuna.load_study(
        storage=f"sqlite:///{(output / 'study.sqlite3').resolve()}", study_name="pilot"
    )
    model = load_sim_config(output / "best.yaml")
    if (
        asdict(model) != asdict(GammaSpace().apply(base.sim_config, study.best_params))
        or study.best_value != result["best_value"]
    ):
        raise ValueError("niezgodne SQLite/model interakcji")
    write_variant(output / "best-variant.yaml", model, policy)
    positive = [
        t for t in study.trials if t.state.name == "COMPLETE" and t.params["gamma"] > 0
    ]
    winner = min(positive, key=lambda t: (t.value, t.number)) if positive else None
    if winner is not None:
        write_variant(
            output / "positive-variant.yaml",
            GammaSpace().apply(base.sim_config, winner.params),
            policy,
        )
    return {
        **cell,
        **result,
        "positive_value": winner.value if winner else None,
        "positive_gamma": winner.params["gamma"] if winner else None,
        "positive_trial": winner.number if winner else None,
        "failed_trials": sum(t.state.name == "FAIL" for t in study.trials),
    }


def _render(table, directory):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.5), layout="constrained", sharey=True)
    for ax, field, title in zip(
        axes,
        ["training_distance", "additional_distance"],
        ["DES treningowe", "Dodatkowe DES, bez refitu"],
    ):
        ax.barh(table.variant, table[field])
        ax.set(xlabel="d na calib", title=title)
    fig.suptitle(
        "Warunkowe warianty przy stałych parametrach nuisance\nPorównanie punktowe; bez CI gamma, wnioskowania przyczynowego lub zamrożenia",
        fontsize=10,
    )
    files = {}
    for ext in ["png", "pdf"]:
        path = directory / f"interactions.{ext}"
        fig.savefig(path, dpi=170)
        files[path.name] = path
    plt.close(fig)
    return files


def calibrate(snapshot, fit, directory, config_path, *, resume=False):
    """Porównuje warianty interakcji przy ustalonych parametrach bazowych.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        fit: Katalog źródłowego dopasowania.
        directory: Katalog artefaktów eksperymentu.
        config_path: Ścieżka pliku konfiguracji eksperymentu.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.

    Returns:
        Ścieżka raportu z decyzją i diagnostyką wariantów.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify; wymagane jawne --resume;
            niepoprawny projekt interakcji; wymagana zgodna migawka i baseline gamma=0;
            dodatkowe seedy muszą być rozłączne; źródłowy score nie jest odtwarzany.
    """
    if (directory / "report").exists():
        raise ValueError("raport jest niezmienny; użyj --verify")
    if directory.exists() and not resume:
        raise ValueError("wymagane jawne --resume")
    options = yaml.safe_load(config_path.read_text())["calibration"]["interaction_fit"]
    if (
        options["default_trials"] < 2
        or options["workers"] < 1
        or options["startup_trials"] < 1
        or not options["sampler_seeds"]
        or len(set(options["sampler_seeds"])) != len(options["sampler_seeds"])
        or options["gamma_bounds"]["low"] != 0
        or options["gamma_bounds"]["high"] <= 0
        or not options["blocking_gains"]
        or 0.0 not in options["blocking_gains"]
        or any(not 0 <= g <= 1 for g in options["blocking_gains"])
        or options["material_improvement_fraction"] < 0
    ):
        raise ValueError("niepoprawny projekt interakcji")
    with (
        exclusive_run(directory),
        tempfile.TemporaryDirectory(prefix="krakbus-interaction-study-") as tmp,
    ):
        work = Path(tmp)
        with exclusive_run(fit):
            item = read_run(fit, work)
            parent = item["record"]["contract"]
            check_runtime(parent)
            verify_snapshot(snapshot)
            if (
                sha256(snapshot / "snapshot.json") != parent["snapshot_sha256"]
                or item["model"].model.gamma != 0
            ):
                raise ValueError("wymagana zgodna migawka i baseline gamma=0")
            seeds = item["record"]["settings"]["seeds"]
            if not options["evaluation_seeds"] or set(
                options["evaluation_seeds"]
            ) & set(seeds):
                raise ValueError("dodatkowe seedy muszą być rozłączne")
            objective = FrozenObjective(
                item["features"],
                pd.read_parquet(fit / "prepared/excluded.parquet").set_index("feature"),
            )
            base = CalibrationContext.load(snapshot, parent["routes"])
            base.sim_config = item["model"]
            context = InteractionContext(
                base, InteractionPolicy("route", options["clearance_window_s"], 0.0)
            )
            fast = context.evaluate(base.sim_config, seeds)
            simpy = context.evaluate_engine(base.sim_config, seeds, "simpy")
            pd.testing.assert_frame_equal(
                fast, simpy, check_exact=False, atol=1e-6, rtol=0
            )
            if not np.isclose(
                objective.distance(fast),
                item["result"]["best_value"],
                rtol=0,
                atol=1e-10,
            ):
                raise ValueError("źródłowy score nie jest odtwarzany")
            new_files = [
                Path(__file__),
                Path(__file__).with_name("interaction_fit.py"),
                ROOT / "src/krakbus/sim/interactions.py",
            ]
            common = {
                "schema_version": 1,
                "routes": parent["routes"],
                "seeds": seeds,
                "source_fit_sha256": sha256(fit / "prepared/snapshot.json"),
                "source_best_sha256": sha256(fit / "best.yaml"),
                "snapshot_sha256": parent["snapshot_sha256"],
                "code": {p: sha256(ROOT / p) for p in parent["code"]}
                | {str(p.relative_to(ROOT)): sha256(p) for p in new_files},
                "versions": parent["versions"],
            }
            sources = {
                "config.yaml": config_path,
                "model.yaml": fit / "best.yaml",
                "fit-prepared.json": fit / "prepared/snapshot.json",
                "training-snapshot.json": snapshot / "snapshot.json",
                "objective.parquet": fit / "prepared/objective.parquet",
                **{p.name: p for p in new_files},
            }
            prepared = create_snapshot(
                directory,
                "prepared",
                {"options": options, "contract": common},
                {
                    "baseline-fast.parquet": fast.rename_axis("feature").reset_index(),
                    "baseline-simpy.parquet": simpy.rename_axis(
                        "feature"
                    ).reset_index(),
                    "baseline-diagnostics.parquet": context.last_diagnostics,
                },
                sources,
            )
        cells = [
            {"id": f"{scope}-{seed}", "scope": scope, "seed": seed}
            for scope in ["route", "stop"]
            for seed in options["sampler_seeds"]
        ]
        args = (base, objective, common, directory, options)
        if options["workers"] == 1:
            _initialize(*args)
            rows = [_fit_cell(cell) for cell in cells]
        else:
            with ProcessPoolExecutor(
                max_workers=options["workers"],
                mp_context=multiprocessing.get_context("spawn"),
                initializer=_initialize,
                initargs=args,
            ) as pool:
                rows = list(pool.map(_fit_cell, cells))
        variants = [
            (
                "baseline",
                base.sim_config,
                InteractionPolicy("route", options["clearance_window_s"], 0.0),
            )
        ]
        for scope in ["route", "stop"]:
            candidates = [
                row
                for row in rows
                if row["scope"] == scope and row["positive_value"] is not None
            ]
            if candidates:
                winner = min(
                    candidates, key=lambda row: (row["positive_value"], row["id"])
                )
                model, policy = load_variant(
                    directory / "jobs" / winner["id"] / "positive-variant.yaml"
                )
                variants.append(("positive-" + scope, model, policy))
        variants.extend(
            (
                f"blocking-{gain:g}",
                base.sim_config,
                InteractionPolicy("stop", options["clearance_window_s"], gain),
            )
            for gain in options["blocking_gains"]
            if gain > 0
        )
        comparison, diagnostics, model_files = [], [], {}
        for name, model, policy in variants:
            variant_context = InteractionContext(base, policy)
            training = variant_context.evaluate(model, seeds)
            train_diagnostics = variant_context.last_diagnostics.assign(
                variant=name, seed_group="training"
            )
            additional = variant_context.evaluate(model, options["evaluation_seeds"])
            diagnostics.extend(
                [
                    train_diagnostics,
                    variant_context.last_diagnostics.assign(
                        variant=name, seed_group="additional"
                    ),
                ]
            )
            comparison.append(
                {
                    "variant": name,
                    "gamma": model.model.gamma,
                    "blocking_gain": policy.blocking_gain,
                    "scope": policy.gamma_scope,
                    "training_distance": objective.distance(training),
                    "additional_distance": objective.distance(additional),
                }
            )
            path = work / f"{name}.yaml"
            write_variant(path, model, policy)
            model_files[f"variants/{name}.yaml"] = path
        table = pd.DataFrame(comparison)
        baseline_score = float(
            table.loc[table.variant.eq("baseline"), "training_distance"].iloc[0]
        )
        winner = table.sort_values(["training_distance", "variant"]).iloc[0]
        improvement = (
            (baseline_score - winner.training_distance) / baseline_score
            if baseline_score
            else 0.0
        )
        metadata = {
            "nuisance_fixed": True,
            "freeze_performed": False,
            "partition": "calib",
            "days": sorted(base.networks),
            "options": options,
            "contract": common,
            "conditional_training_winner": winner.variant,
            "conditional_relative_improvement": float(improvement),
            "requires_joint_nuisance_fit": bool(
                improvement > options["material_improvement_fraction"]
            ),
            "warning": "Conditional comparison at fixed nuisance parameters; no parameter CI, causal estimate, or final model selection. Event clock may differ from nominal times under the inherited linear-delay approximation; see diagnostics.",
        }
        files = {
            f"inputs/{name}": prepared / name
            for name in verify_snapshot(prepared)["files"]
        } | {
            "prepared.json": prepared / "snapshot.json",
            **model_files,
            **_render(table, work),
        }
        for cell in cells:
            job = directory / "jobs" / cell["id"]
            for path in job.rglob("*"):
                if path.is_file() and path.suffix in (
                    ".yaml",
                    ".json",
                    ".parquet",
                    ".sqlite3",
                ):
                    files[f"jobs/{cell['id']}/{path.relative_to(job)}"] = path
        path = create_snapshot(
            directory,
            "report",
            metadata,
            {
                "comparison.parquet": table,
                "cells.parquet": pd.DataFrame(rows),
                "diagnostics.parquet": pd.concat(diagnostics, ignore_index=True),
            },
            files,
        )
        logger.info("Warianty interakcji: %s\n%s", path, table.to_string(index=False))
        return path


def main(argv=None):
    """Uruchamia interfejs CLI: Warunkowe gamma route/stop i sweep blokowania; bez fitu na valid.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--fit", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        logger.info(
            "SHA poprawne: %s",
            verify_snapshot(args.output / "report")["metadata"][
                "conditional_training_winner"
            ],
        )
        return
    if args.snapshot is None or args.fit is None:
        parser.error("wymagane --snapshot i --fit")
    calibrate(args.snapshot, args.fit, args.output, args.config, resume=args.resume)


if __name__ == "__main__":
    main()
