"""Wspólny fit grup częstotliwości bez linii walidacyjnych; globalne u/e_d/γ stałe."""

import argparse
import json
import multiprocessing
import tempfile
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.empirical_boundary import audit_training_boundary
from krakbus.calib.fit import fit_study
from krakbus.calib.groups import GroupSpace, group_plan, route_descriptors
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability import check_runtime, read_run
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.sim.params import load_sim_config, local_params


def group_settings(raw, space, config, seed):
    """Buduje granice parametrów grup i ustawienia samplera.

    Args:
        raw: Słownik konfiguracji kalibracji z granicami parametrów.
        space: Przestrzeń udostępniająca odczyt i zastosowanie parametrów.
        config: Konfiguracja symulacji z parametrami modelu.
        seed: Nieujemny seed generatora losowego.

    Returns:
        Ustawienia fitu dopasowane do przestrzeni grupowej.
    """
    settings = deepcopy(raw["fit"])
    settings.pop("default_trials", None)
    original = settings.pop("bounds")
    settings["bounds"] = {
        name: deepcopy(original[name.split(".", 2)[2]]) for name in space.values(config)
    }
    for name, bound in settings["bounds"].items():
        if name.endswith("loop.delta_sd_s"):
            bound["low"] = max(
                bound["low"], raw["sensitivity"]["nondegenerate_delta_sd_floor_s"]
            )
    settings["sampler_seed"] = seed
    return settings


def layer_payload(config, plan):
    """Buduje warstwę grupową z medianowym wariantem pooled.

    Args:
        config: Konfiguracja symulacji z parametrami modelu.
        plan: Plan grup z przypisaniami, członkostwem i rolami linii.

    Returns:
        Treść warstwy grup, przypisań i pochodzenia dla walidacji.
    """
    groups = {
        group: {
            k: v
            for k, v in asdict(local_params(config.model, routes[0])).items()
            if k in ("drift_s_per_min", "eta", "loop")
        }
        for group, routes in plan["members"].items()
    }
    space = GroupSpace({"pooled": plan["training_routes"]})
    # Pooled to mediana składowych dopasowanych linii treningowych, bez osobnego fitu MLE.
    pooled = space.apply(config, space.values(config))
    groups["pooled"] = asdict(local_params(pooled.model, plan["training_routes"][0]))
    return {
        "schema_version": 1,
        "status": "frozen_for_validation",
        "grouping": plan,
        "groups": groups,
        "fallback": "pooled: componentwise median of fitted training locals; not a separate MLE",
    }


def _job(task):
    snapshot, output, seed, raw, contract = task
    setup_logging()
    source = output / "source"
    ctx = CalibrationContext.load(snapshot, contract["routes"])
    ctx.sim_config = load_sim_config(source / "model.yaml")
    plan = yaml.safe_load((source / "group-plan.yaml").read_text())
    space = GroupSpace(plan["members"], tuple(plan["excluded_routes"]))
    objective = FrozenObjective(
        pd.read_parquet(source / "objective.parquet").set_index("feature"),
        pd.read_parquet(source / "excluded.parquet").set_index("feature"),
    )
    target = output / f"seed-{seed}"
    result = fit_study(
        ctx,
        objective,
        group_settings(raw, space, ctx.sim_config, seed),
        contract,
        target,
        raw["groups"]["default_trials"],
        resume=(target / "prepared").exists(),
        space=space,
    )
    model = load_sim_config(target / "best.yaml")
    diagnostic = objective.distance(
        ctx.evaluate(model, raw["groups"]["evaluation_seeds"])
    )
    return {"sampler_seed": seed, **result, "additional_seed_value": diagnostic}


def calibrate(snapshot, fit, output, config=DEFAULT_CONFIG, interaction_report=None):
    """Porównuje grupowe warianty kalibracji na treningowej migawce.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        fit: Katalog źródłowego dopasowania.
        output: Katalog docelowy artefaktów.
        config: Ścieżka głównej konfiguracji projektu.
        interaction_report: Raport decyzji o interakcjach wymagany przed fitami grup.

    Returns:
        Ścieżka raportu z wynikami i wybranym wariantem.

    Raises:
        ValueError: Wymagany zakończony raport decyzji o interakcjach; interakcje
            wymagają wspólnego refitu lub inny model źródłowy; raport niezmienny; nowy
            katalog albo verify_snapshot; inna migawka treningowa.
    """
    raw = yaml.safe_load(config.read_text())["calibration"]
    excluded = raw["validation_routes"]
    if interaction_report is None:
        raise ValueError("wymagany zakończony raport decyzji o interakcjach")
    decision = verify_snapshot(interaction_report)["metadata"]
    if decision["requires_joint_nuisance_fit"] or sha256(fit / "best.yaml") != sha256(
        interaction_report / "inputs/model.yaml"
    ):
        raise ValueError("interakcje wymagają wspólnego refitu lub inny model źródłowy")
    if (output / "report").exists():
        raise ValueError("raport niezmienny; nowy katalog albo verify_snapshot")
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as temporary:
        work = Path(temporary)
        run = read_run(fit, work)
        check_runtime(run["record"]["contract"])
        contract = run["record"]["contract"]
        if contract["snapshot_sha256"] != sha256(snapshot / "snapshot.json"):
            raise ValueError("inna migawka treningowa")
        routes = contract["routes"]
        ctx = CalibrationContext.load(snapshot, routes)
        audit = audit_training_boundary(ctx, routes, excluded)
        features = route_descriptors(ctx.networks)
        plan = group_plan(features, routes, excluded)
        space = GroupSpace(plan["members"], tuple(excluded))
        projected = space.apply(run["model"], space.values(run["model"]))
        # Mediana grupowa jest rzeczywistym baseline, nie indywidualny fit korytarza.
        raw_model = yaml.safe_load((fit / "best.yaml").read_text())
        raw_model["model"] = asdict(projected.model)
        raw_model["model"].pop("periods")
        (work / "model.yaml").write_text(
            yaml.safe_dump(json.loads(json.dumps(raw_model)))
        )
        (work / "group-plan.yaml").write_text(
            yaml.safe_dump(json.loads(json.dumps(plan)))
        )
        own = ["groups.py", "group_fit.py", "empirical_boundary.py"]
        new_contract = {
            "schema_version": 1,
            "stage": space.stage,
            "routes": routes,
            "source_fit_sha256": sha256(fit / "prepared/snapshot.json"),
            "source_model_sha256": sha256(fit / "best.yaml"),
            "snapshot_sha256": sha256(snapshot / "snapshot.json"),
            "sim_config": asdict(projected),
            "group_plan": plan,
            "code": {
                **{
                    k: v
                    for k, v in contract["code"].items()
                    if k
                    not in [
                        "src/krakbus/calib/stability.py",
                        "src/krakbus/calib/validation.py",
                    ]
                },
                **{
                    f"src/krakbus/calib/{name}": sha256(
                        ROOT / "src/krakbus/calib" / name
                    )
                    for name in own
                },
            },
            "versions": contract["versions"],
        }
        create_snapshot(
            output,
            "source",
            {"contract": new_contract, "options": raw["groups"]},
            {
                "route-descriptors.parquet": features.reset_index(),
                "boundary-audit.parquet": audit,
            },
            {
                "model.yaml": work / "model.yaml",
                "group-plan.yaml": work / "group-plan.yaml",
                "objective.parquet": fit / "prepared/objective.parquet",
                "excluded.parquet": fit / "prepared/excluded.parquet",
                "source-model.yaml": fit / "best.yaml",
                "config.yaml": config,
                "interaction-decision.json": interaction_report / "snapshot.json",
            },
        )
    with ProcessPoolExecutor(
        max_workers=raw["groups"]["workers"],
        mp_context=multiprocessing.get_context("spawn"),
    ) as pool:
        results = list(
            pool.map(
                _job,
                [
                    (snapshot, output, seed, raw, new_contract)
                    for seed in raw["groups"]["sampler_seeds"]
                ],
            )
        )
    # Dodatkowe seedy służą diagnostyce; wyboru dokonuje treningowy best_value.
    winner = min(results, key=lambda r: (r["best_value"], r["sampler_seed"]))
    selected = output / f"seed-{winner['sampler_seed']}"
    model = load_sim_config(selected / "best.yaml")
    payload = layer_payload(model, plan)
    payload["provenance"] = {
        "source_global_model_sha256": sha256(fit / "best.yaml"),
        "training_snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "selected_sampler_seed": winner["sampler_seed"],
        "selection": "minimum training d only",
        "results": results,
    }
    (output / "groups.yaml").write_text(
        yaml.safe_dump(json.loads(json.dumps(payload)), sort_keys=False)
    )
    sources = {"groups.yaml": output / "groups.yaml"}
    for folder in [
        output / "source",
        *[output / f"seed-{r['sampler_seed']}" for r in results],
    ]:
        verify_snapshot(folder if folder.name == "source" else folder / "prepared")
        sources.update(
            {str(p.relative_to(output)): p for p in folder.rglob("*") if p.is_file()}
        )
    return create_snapshot(
        output,
        "report",
        {"selected": winner, "training_routes": routes, "excluded_routes": excluded},
        {"results.parquet": pd.DataFrame(results)},
        sources,
    )


def main(argv=None):
    """Uruchamia interfejs CLI: Wspólny fit grup częstotliwości bez linii walidacyjnych; globalne u/e_d/γ stałe.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["snapshot", "fit", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--interaction-report", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args(argv)
    setup_logging()
    calibrate(
        args.snapshot, args.fit, args.output, args.config, args.interaction_report
    )


if __name__ == "__main__":
    main()
