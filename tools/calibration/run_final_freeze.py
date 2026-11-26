"""Przygotowuje niezmienne źródła, obserwacje i podział końcowej serii."""

import argparse
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

import pandas as pd
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT, load_config
from krakbus.logger import setup_logging
from krakbus.observed.pipeline import run
from krakbus.validation.final_freeze import qualify_days

logger = logging.getLogger(__name__)


def prepare_sources(root, protocol):
    """Zamraża lokalne pliki loggera albo weryfikuje istniejącą kopię tej wersji."""
    existing = root / "raw-inputs"
    if existing.exists():
        record = verify_snapshot(existing)
        if record["metadata"]["decision_sha256"] != sha256(protocol):
            raise ValueError("zmieniona decyzja zamrożenia; wymagana nowa wersja")
        return existing
    raw = ROOT / "data/raw_A"
    files = sorted(
        [
            *raw.glob("static/*.zip"),
            *raw.glob("vehicle_positions/date=*/*.parquet"),
            *raw.glob("trip_updates/date=*/*.parquet"),
        ]
    )
    if not files:
        raise ValueError("brak źródeł loggera")
    sources = {str(p.relative_to(raw)): p for p in files}
    sources.update(
        {
            "configuration/config.yaml": ROOT / "configs/config.yaml",
            "configuration/special_days.yaml": ROOT / "configs/special_days.yaml",
            "configuration/decision.yaml": protocol,
        }
    )
    return create_snapshot(
        root,
        "raw-inputs",
        {
            "schema_version": 1,
            "decision_sha256": sha256(protocol),
            "source_count": len(files),
            "source_bytes": sum(p.stat().st_size for p in files),
        },
        {},
        sources,
    )


def _portable(path):
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def observations_config(root, raw, *, config_dir):
    """Tworzy osobną konfigurację pipeline'u z zamrożonych ustawień źródeł."""
    original = yaml.safe_load((raw / "configuration/config.yaml").read_text())
    config = {key: original[key] for key in ["data", "events", "chains", "days"]}
    config["data"]["raw_dir"] = _portable(raw)
    config["data"]["processed_dir"] = _portable(root / "observations")
    config["days"]["special_days_file"] = _portable(
        raw / "configuration/special_days.yaml"
    )
    # Rejestr jakości nie zmienia ról po późniejszym zapisaniu finalnego podziału.
    config["days"]["split_file"] = None
    path = config_dir / "observations.yaml"
    if path.exists() and yaml.safe_load(path.read_text()) != config:
        raise ValueError("zmieniona konfiguracja obserwacji")
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(config, sort_keys=False, allow_unicode=True))
    return path


def freeze_split(root, protocol, config_path):
    """Zapisuje kohorty z jakości oraz utrwala pliki każdej przyjętej doby."""
    decision = yaml.safe_load(protocol.read_text())
    config = load_config(config_path)
    ledger = config.data.processed_dir / "days.csv"
    if not ledger.exists():
        raise ValueError("najpierw dokończ przetwarzanie obserwacji")
    registry = pd.read_csv(ledger, dtype={"service_date": str})
    cohort = qualify_days(registry, decision, config)
    accepted = cohort.loc[cohort.cohort.ne("excluded")]
    if not all(
        accepted.cohort.eq(name).any() for name in ["calib", "selection", "test"]
    ):
        raise ValueError("brak zwykłych kompletnych dni w jednej z kohort")
    sources = {
        "decision.yaml": protocol,
        "observations.yaml": config_path,
        "days.csv": ledger,
        "observations-manifest.json": config.data.processed_dir / "manifest.json",
    }
    for day in accepted.service_date:
        for kind in ["events", "chains"]:
            path = config.data.processed_dir / kind / f"{day}.parquet"
            if not path.exists():
                raise ValueError("brak artefaktu dnia: " + str(path))
            sources[f"{kind}/{day}.parquet"] = path
    split = {
        name: rows.service_date.tolist()
        for name, rows in cohort.groupby("cohort", sort=True)
    }
    meta = {
        "schema_version": 1,
        "raw_snapshot_sha256": sha256(root / "raw-inputs/snapshot.json"),
        "decision_sha256": sha256(protocol),
        "cohorts": split,
        "quality_only_no_model_scores": True,
    }
    target = create_snapshot(
        root, "cohort-inputs", meta, {"cohorts.parquet": cohort}, sources
    )
    public = protocol.parent / "split.yaml"
    content = {
        "schema_version": 1,
        "snapshot_sha256": sha256(target / "snapshot.json"),
        "cohorts": split,
    }
    if public.exists() and yaml.safe_load(public.read_text()) != content:
        raise ValueError("zmieniony końcowy podział; wymagana nowa wersja")
    public.write_text(yaml.safe_dump(content, sort_keys=False, allow_unicode=True))
    return target


def verify_training_inputs(root, config_dir):
    """Odrzuca podział lub dane treningowe niezgodne z migawką kohort."""
    frozen = verify_snapshot(root / "cohort-inputs")
    public = yaml.safe_load((config_dir / "split.yaml").read_text())
    if (
        public["snapshot_sha256"] != sha256(root / "cohort-inputs/snapshot.json")
        or public["cohorts"] != frozen["metadata"]["cohorts"]
    ):
        raise ValueError("zmieniony zamrożony podział kohort")
    if (
        "observations.yaml" in frozen["files"]
        and sha256(config_dir / "observations.yaml")
        != frozen["files"]["observations.yaml"]
    ):
        raise ValueError("zmieniona konfiguracja obserwacji")
    days = frozen["metadata"]["cohorts"]["calib"]
    for day in days:
        for kind in ["events", "chains"]:
            relative = f"{kind}/{day}.parquet"
            if sha256(root / "observations" / relative) != frozen["files"][relative]:
                raise ValueError("zmienione obserwacje treningowe: " + relative)
    if (root / "training/snapshot.json").exists():
        training = verify_snapshot(root / "training")
        if training["metadata"]["split"]["calib"] != days:
            raise ValueError("niezgodne dni istniejącego treningu")
        for day in days:
            for kind in ["events", "chains"]:
                relative = f"{kind}/{day}.parquet"
                if (
                    training["files"].get("raw/" + relative)
                    != frozen["files"][relative]
                ):
                    raise ValueError("niezgodne źródła istniejącego treningu")
    return list(days)


def freeze_corridor_configs(root, configs):
    """Kopiuje konfiguracje restartów do niezmiennej migawki niezależnie od ścieżki."""
    snapshot = create_snapshot(
        root,
        "corridor-configs",
        {"sampler_seeds": sorted(configs)},
        {},
        {f"seed-{seed}.yaml": path for seed, path in configs.items()},
    )
    return {seed: snapshot / f"seed-{seed}.yaml" for seed in configs}


def prepare_training(root, config_dir):
    """Buduje treningowe wsparcie wszystkich linii bez danych wyboru i testu."""
    from krakbus.calib.prepare import build_snapshot, inspect_inputs

    protocol = yaml.safe_load((config_dir / "split.yaml").read_text())
    calib = verify_training_inputs(root, config_dir)
    raw = yaml.safe_load((root / "raw-inputs/configuration/config.yaml").read_text())
    observed = yaml.safe_load((config_dir / "observations.yaml").read_text())
    for key in ["data", "events", "chains", "days"]:
        raw[key] = observed[key]
    raw["calibration"]["fit"]["bounds"]["eta.df"]["low"] = 5.0
    raw["calibration"]["corridor"]["default_trials"] = 128
    raw["calibration"]["corridor"]["sampler_seed"] = 40101
    raw["calibration"]["groups"]["sampler_seeds"] = [40201, 40202]
    raw["calibration"]["groups"]["default_trials"] = 96
    raw["calibration"]["final_route_restart_seeds"] = [40301, 40302]
    raw["validation"]["calibration_days"] = calib
    raw["validation"]["cohorts"] = {
        "valid": protocol["cohorts"]["selection"],
        "weekend": [],
        "out_of_time": [],
        "special": [],
    }
    config_path = config_dir / "calibration.yaml"
    if config_path.exists() and yaml.safe_load(config_path.read_text()) != raw:
        raise ValueError("zmieniona konfiguracja końcowej kalibracji")
    config_path.write_text(yaml.safe_dump(raw, sort_keys=False, allow_unicode=True))
    sim = yaml.safe_load((ROOT / "configs/sim.yaml").read_text())
    sim["model"]["not_before_schedule"] = True
    sim["model"]["min_travel_s"] = 1.0
    sim["model"]["eta"]["df"] = 5.0
    sim_path = config_dir / "initial-model.yaml"
    if sim_path.exists() and yaml.safe_load(sim_path.read_text()) != sim:
        raise ValueError("zmieniony początkowy model końcowej kalibracji")
    sim_path.write_text(yaml.safe_dump(sim, sort_keys=False, allow_unicode=True))
    if (root / "training/snapshot.json").exists():
        record = verify_snapshot(root / "training")
        if (
            record["files"]["config.yaml"] != sha256(config_path)
            or record["files"]["sim.yaml"] != sha256(sim_path)
            or record["metadata"]["cohort_snapshot_sha256"]
            != sha256(root / "cohort-inputs/snapshot.json")
        ):
            raise ValueError("zmienione źródła istniejącego treningu")
        return root / "training"
    processed = load_config(config_path).data.processed_dir
    routes = sorted(
        {
            str(route)
            for day in calib
            for route in pd.read_parquet(
                processed / "events" / f"{day}.parquet", columns=["route_id"]
            ).route_id.dropna()
        }
    )
    fingerprints, _ = inspect_inputs(processed, calib)
    frozen = verify_snapshot(root / "cohort-inputs")
    for day in calib:
        for kind in ["events", "chains"]:
            if fingerprints[day][kind] != frozen["files"][f"{kind}/{day}.parquet"]:
                raise ValueError("zmienione obserwacje podczas przygotowania treningu")
    split = {
        "schema_version": 1,
        "calib": calib,
        "valid": [],
        "excluded": protocol["cohorts"]["excluded"],
    }
    logger.info("Przygotowanie treningu: %d dni, %d linii", len(calib), len(routes))
    base = build_snapshot(
        load_config(config_path),
        config_path,
        sim_path,
        split,
        fingerprints,
        "final-training-source-v1",
        routes,
    )
    record = verify_snapshot(base)
    plan = pd.read_parquet(
        base / "plan.parquet", columns=["service_date", "trip_id", "route_id"]
    )
    boundary = pd.read_parquet(base / "boundary.parquet")
    protected = set(raw["calibration"]["validation_routes"])
    label = plan[["service_date", "trip_id", "route_id"]].drop_duplicates()
    boundary = boundary.merge(
        label, on=["service_date", "trip_id"], validate="many_to_one"
    )
    removed = int(boundary.route_id.astype(str).isin(protected).sum())
    boundary = boundary.loc[~boundary.route_id.astype(str).isin(protected)].drop(
        columns="route_id"
    )
    sources = {
        name: base / name for name in record["files"] if name != "boundary.parquet"
    }
    training = create_snapshot(
        root,
        "training",
        {
            **record["metadata"],
            "spatial_holdout_routes": sorted(protected),
            "protected_boundary_rows_removed": removed,
            "cohort_snapshot_sha256": sha256(root / "cohort-inputs/snapshot.json"),
        },
        {"boundary.parquet": boundary},
        sources,
    )
    (root / "training-source.json").write_text(
        json.dumps(
            {
                "training": _portable(training),
                "sha256": sha256(training / "snapshot.json"),
                "routes": len(routes),
                "days": calib,
                "protected_boundary_rows_removed": removed,
            },
            indent=2,
        )
        + "\n"
    )
    logger.info(
        "Trening gotowy: %s; usunięte chronione końce bankowe: %d",
        sha256(training / "snapshot.json"),
        removed,
    )

    return training


def select_corridor(root, seeds, trials):
    """Wybiera minimum treningowego celu dopiero po ukończeniu obu budżetów."""
    rows, sources = [], {}
    for seed in seeds:
        own = root / f"seed-{seed}"
        result = json.loads((own / "result.json").read_text())
        if result["n_trials"] != trials:
            raise ValueError("nieukończony budżet korytarza")
        frame = pd.read_parquet(own / "trials.parquet")
        if len(frame) != trials or not frame.state.isin(["COMPLETE", "FAIL"]).all():
            raise ValueError("nieukończona historia budżetu korytarza")
        completed = frame.loc[frame.state.eq("COMPLETE"), "value"]
        if completed.empty or float(completed.min()) != result["best_value"]:
            raise ValueError("niezgodne minimum treningowe")
        verify_snapshot(own / "prepared")
        rows.append(
            {
                "seed": seed,
                **result,
                "model_sha256": sha256(own / "best.yaml"),
                "trials_sha256": sha256(own / "trials.parquet"),
                "prepared_sha256": sha256(own / "prepared/snapshot.json"),
            }
        )
        for name in ["result.json", "best.yaml", "trials.parquet"]:
            sources[f"seed-{seed}/{name}"] = own / name
    best = min(rows, key=lambda row: (row["best_value"], row["seed"]))
    result = {
        "selected_seed": best["seed"],
        "best_value": best["best_value"],
        "model_sha256": best["model_sha256"],
        "selection": "minimum_training_distance",
        "restarts": rows,
    }
    snapshot = create_snapshot(root, "selection", result, {}, sources)
    result["selection_snapshot_sha256"] = sha256(snapshot / "snapshot.json")
    (root / "selection.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def run_corridor(root, config_dir):
    """Uruchamia dwa wznawialne restarty w zamrożonej kopii kodu."""
    from krakbus.validation.scaleout_run import freeze_worker

    training = prepare_training(root, config_dir)
    seeds = [40101, 40102]
    raw = yaml.safe_load((config_dir / "calibration.yaml").read_text())
    configs = {}
    for seed in seeds:
        own = json.loads(json.dumps(raw))
        own["calibration"]["corridor"]["sampler_seed"] = seed
        path = config_dir / f"calibration-corridor-{seed}.yaml"
        if path.exists() and yaml.safe_load(path.read_text()) != own:
            raise ValueError("zmieniona konfiguracja restartu")
        path.write_text(yaml.safe_dump(own, sort_keys=False, allow_unicode=True))
        configs[seed] = path
    frozen_configs = freeze_corridor_configs(root, configs)
    worker = freeze_worker(ROOT, root / "worker")
    output = root / "corridor"
    output.mkdir(exist_ok=True)
    for seed in seeds:
        fit = output / f"seed-{seed}"
        command = [
            sys.executable,
            "-c",
            "from krakbus.calib.corridor import main; main()",
            "--snapshot",
            str(training),
            "--output",
            str(fit),
            "--config",
            str(frozen_configs[seed]),
            "--trials",
            "128",
        ]
        if (fit / "prepared/snapshot.json").exists():
            command.append("--resume")
        state = {
            "stage": "corridor",
            "status": "running",
            "seed": seed,
            "trials_per_restart": 128,
            "training_sha256": sha256(training / "snapshot.json"),
            "worker_sha256": sha256(worker / "snapshot.json"),
        }
        (root / "fit-progress.json").write_text(json.dumps(state, indent=2) + "\n")
        with (output / f"seed-{seed}.log").open("a") as log:
            subprocess.run(
                command,
                cwd=worker,
                env={
                    **os.environ,
                    "PYTHONPATH": str(worker / "src"),
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1",
                },
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
    result = select_corridor(output, seeds, 128)
    (root / "fit-progress.json").write_text(
        json.dumps({"stage": "corridor", "status": "complete", **result}, indent=2)
        + "\n"
    )
    return result


def run_layers(root, config_dir, *, corridor_trials=128):
    """Wznawia kontrolę interakcji i fit grup po obu pełnych fitach wspólnych.

    Ustawienia, wybrany model, trening i kod są wiązane przed pierwszym jobem.
    Wskazanie konieczności wspólnego refitu zatrzymuje dalsze dopasowanie grup.
    """
    verify_training_inputs(root, config_dir)
    selected = select_corridor(root / "corridor", [40101, 40102], corridor_trials)
    fit = root / "corridor" / f"seed-{selected['selected_seed']}"
    training = root / "training"
    worker = (root / "worker").resolve()
    verify_snapshot(worker)
    inputs = create_snapshot(
        root,
        "layers-inputs",
        {"selected_seed": selected["selected_seed"]},
        {},
        {
            "calibration.yaml": config_dir / "calibration.yaml",
            "training.json": training / "snapshot.json",
            "worker.json": worker / "snapshot.json",
            "model.yaml": fit / "best.yaml",
        },
    )
    config = inputs / "calibration.yaml"
    for name, module in [
        ("interactions", "interaction_study"),
        ("groups", "group_fit"),
    ]:
        target = root / name
        state = {"stage": name, "status": "running"}
        try:
            if not (target / "report/snapshot.json").exists():
                command = [
                    sys.executable,
                    "-c",
                    f"from krakbus.calib.{module} import main; main()",
                    "--snapshot",
                    str(training),
                    "--fit",
                    str(fit),
                    "--output",
                    str(target),
                    "--config",
                    str(config),
                ]
                if name == "interactions" and target.exists():
                    command.append("--resume")
                if name == "groups":
                    command.extend(
                        ["--interaction-report", str(root / "interactions/report")]
                    )
                (root / "fit-progress.json").write_text(
                    json.dumps(state, indent=2) + "\n"
                )
                with (root / f"{name}.log").open("a") as log:
                    subprocess.run(
                        command,
                        cwd=worker,
                        env={
                            **os.environ,
                            "PYTHONPATH": str(worker / "src"),
                            "OPENBLAS_NUM_THREADS": "1",
                            "OMP_NUM_THREADS": "1",
                        },
                        stdout=log,
                        stderr=subprocess.STDOUT,
                        check=True,
                    )
            report = verify_snapshot(target / "report")
            report_config = (
                "inputs/config.yaml" if name == "interactions" else "source/config.yaml"
            )
            if report["files"].get(report_config) != sha256(config):
                raise ValueError("inna konfiguracja raportu: " + name)
            if name == "interactions":
                if report["metadata"]["requires_joint_nuisance_fit"]:
                    raise ValueError("interakcje wymagają wspólnego refitu")
                if sha256(target / "report/inputs/model.yaml") != sha256(
                    fit / "best.yaml"
                ):
                    raise ValueError("inny model źródłowy raportu interakcji")
            state.update(
                status="complete",
                report_sha256=sha256(target / "report/snapshot.json"),
            )
        except BaseException as exc:
            state.update(status="failed", error=str(exc))
            raise
        finally:
            (root / "fit-progress.json").write_text(json.dumps(state, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--phase",
        choices=[
            "sources",
            "observations",
            "split",
            "training",
            "corridor",
            "layers",
            "verify",
        ],
        required=True,
    )
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    parser.add_argument(
        "--protocol", type=Path, default=ROOT / "configs/final/v1/decision.yaml"
    )
    args = parser.parse_args()
    setup_logging()
    root = args.root.resolve()
    if (
        root == (ROOT / "data/processed").resolve()
        or root == (ROOT / "data/raw_A").resolve()
    ):
        raise ValueError("wymagany osobny katalog końcowej wersji")
    raw = prepare_sources(root, args.protocol)
    config = observations_config(root, raw, config_dir=args.protocol.parent)
    if args.phase == "observations":
        run(load_config(config))
    elif args.phase == "split":
        freeze_split(root, args.protocol, config)
    elif args.phase == "training":
        prepare_training(root, args.protocol.parent)
    elif args.phase == "corridor":
        run_corridor(root, args.protocol.parent)
    elif args.phase == "layers":
        run_layers(root, args.protocol.parent)
    elif args.phase == "verify":
        verify_snapshot(root / "cohort-inputs")


if __name__ == "__main__":
    main()
