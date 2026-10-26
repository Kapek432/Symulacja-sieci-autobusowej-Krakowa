"""Publikacja zweryfikowanego punktu operacyjnego M3 i rejestru prognoz OOS."""

import argparse
import hashlib
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

import optuna
import yaml

from krakbus.calib.groups import GroupSpace
from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.calib.stability import check_runtime, read_run
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.observed.manifest import atomic_write_bytes
from krakbus.sim.params import load_sim_config


def freeze_layers(fit, groups_report, output, snapshot, config=DEFAULT_CONFIG):
    """Zamraża zgodne warstwy globalną i grupową do późniejszej walidacji.

    Args:
        fit: Katalog źródłowego dopasowania.
        groups_report: Raport wybranego dopasowania grupowego.
        output: Katalog docelowy artefaktów.
        snapshot: Ścieżka utrwalonej migawki danych.
        config: Ścieżka głównej konfiguracji projektu.

    Returns:
        Rejestr utworzonych, zamrożonych modeli.

    Raises:
        ValueError: Istniejące warstwy są zamrożone; wybierz nowy katalog; inna migawka
            treningowa; grupy pochodzą z innej warstwy globalnej/migawki; grupy nie
            odpowiadają wybranemu trialowi SQLite; inne linie treningowe grup i global.
    """
    if (output / "global.yaml").exists() or (output / "groups.yaml").exists():
        raise ValueError("istniejące warstwy są zamrożone; wybierz nowy katalog")
    report = verify_snapshot(groups_report)
    raw_groups = yaml.safe_load((groups_report / "groups.yaml").read_text())
    source = report["metadata"]["selected"]
    job = groups_report / f"seed-{source['sampler_seed']}"
    verify_snapshot(job / "prepared")
    with tempfile.TemporaryDirectory() as temporary:
        run = read_run(fit, Path(temporary))
        check_runtime(run["record"]["contract"])
        contract = run["record"]["contract"]
        if sha256(snapshot / "snapshot.json") != contract["snapshot_sha256"]:
            raise ValueError("inna migawka treningowa")
        identity = calibration_identity(verify_snapshot(snapshot))
        if (
            raw_groups["provenance"]["source_global_model_sha256"]
            != sha256(fit / "best.yaml")
            or raw_groups["provenance"]["training_snapshot_sha256"]
            != contract["snapshot_sha256"]
        ):
            raise ValueError("grupy pochodzą z innej warstwy globalnej/migawki")
        plan = raw_groups["grouping"]
        projected = load_sim_config(groups_report / "source/model.yaml")
        group_model = load_sim_config(job / "best.yaml")
        study = optuna.load_study(
            storage=f"sqlite:///{(job / 'study.sqlite3').resolve()}", study_name="pilot"
        )
        if (
            asdict(
                GroupSpace(plan["members"], tuple(plan["excluded_routes"])).apply(
                    projected, study.best_params
                )
            )
            != asdict(group_model)
            or study.best_value != source["best_value"]
        ):
            raise ValueError("grupy nie odpowiadają wybranemu trialowi SQLite")
        if set(plan["training_routes"]) != set(contract["routes"]):
            raise ValueError("inne linie treningowe grup i global")
        raw = yaml.safe_load((fit / "best.yaml").read_text())
        locals_ = raw["model"].pop("routes")
        raw["calibration"] = {
            "schema_version": 1,
            "calibration_identity": identity,
            "status": "frozen_for_validation",
            "training_routes": sorted(contract["routes"]),
            "excluded_routes": plan["excluded_routes"],
            "source_fit_prepared_sha256": sha256(fit / "prepared/snapshot.json"),
            "source_model_sha256": sha256(fit / "best.yaml"),
            "training_snapshot_sha256": contract["snapshot_sha256"],
            "selection": "minimum training d; gamma=0, blocking_gain=0 after conditional comparison below 2% material threshold",
            "identifiability": "Operational point, not unique parameter identification. Profile compensations; MC30 mean delta vs warm -0.015625, 95% MC bootstrap [-0.034994,0.004069]. No parameter CI.",
            "interaction_policy": {
                "gamma_scope": "route",
                "clearance_window_s": 20.0,
                "blocking_gain": 0.0,
            },
        }
        output.mkdir(parents=True, exist_ok=True)
        atomic_write_bytes(
            output / "global.yaml", yaml.safe_dump(raw, sort_keys=False).encode()
        )
        atomic_write_bytes(
            output / "groups.yaml", (groups_report / "groups.yaml").read_bytes()
        )
        for route, local in locals_.items():
            atomic_write_bytes(
                output / "routes" / f"{route}.yaml",
                yaml.safe_dump(
                    {
                        "schema_version": 1,
                        "route_id": route,
                        "params": local,
                        "provenance": {
                            "fit": "joint corridor",
                            "source_model_sha256": sha256(fit / "best.yaml"),
                        },
                    },
                    sort_keys=False,
                ).encode(),
            )
    return ModelRegistry.load(output)


def verify_model_commit(registry, model_commit):
    """Sprawdza obecność zgodnych warstw modeli we wskazanym commicie Git.

    Args:
        registry: Rejestr zamrożonych warstw globalnej, grupowej i lokalnych.
        model_commit: Pełny hash commitu zawierającego zamrożone modele.

    Raises:
        ValueError: Wymagany pełny hash commitu modeli; commit nie zawiera zgodnych
            global.yaml/groups.yaml; commit nie zawiera zamrożonych modeli.
    """
    if len(model_commit) != 40 or any(
        c not in "0123456789abcdef" for c in model_commit
    ):
        raise ValueError("wymagany pełny hash commitu modeli")
    try:
        for name, checksum in registry.hashes.items():
            relative = (registry.root / name).resolve().relative_to(ROOT)
            content = subprocess.run(
                ["git", "show", f"{model_commit}:{relative.as_posix()}"],
                cwd=ROOT,
                check=True,
                capture_output=True,
            ).stdout
            if hashlib.sha256(content).hexdigest() != checksum:
                raise ValueError("commit nie zawiera zamrożonych modeli")
    except (ValueError, subprocess.CalledProcessError) as exc:
        raise ValueError("commit nie zawiera zgodnych global.yaml/groups.yaml") from exc


def freeze_predictions(registry_path, artifact, model_commit):
    """Wiąże prognozy leave-line-out z warstwami modeli i commitem Git.

    Args:
        registry_path: Katalog rejestru zamrożonych warstw modeli.
        artifact: Katalog zamrożonego artefaktu prognoz.
        model_commit: Pełny hash commitu zawierającego zamrożone modele.

    Returns:
        Treść zapisanego potwierdzenia zamrożenia prognoz.

    Raises:
        ValueError: Inne modele lub niepełne linie prognoz; wymagany pełny hash commitu
            modeli; leave-line-out już zamrożone.
    """
    registry = ModelRegistry.load(registry_path)
    meta = verify_snapshot(artifact)["metadata"]
    if meta["model_hashes"] != registry.hashes or set(meta["routes"]) != set(
        registry.excluded_routes
    ):
        raise ValueError("inne modele lub niepełne linie prognoz")
    if len(model_commit) != 40 or any(
        c not in "0123456789abcdef" for c in model_commit
    ):
        raise ValueError("wymagany pełny hash commitu modeli")
    verify_model_commit(registry, model_commit)
    payload = {
        "schema_version": 1,
        "lol_frozen": True,
        "routes": list(registry.excluded_routes),
        "model_commit": model_commit,
        "model_hashes": registry.hashes,
        "artifact": str(artifact),
        "artifact_sha256": sha256(artifact / "snapshot.json"),
        "prediction_sha256": meta["prediction_sha256"],
        "split": meta["split"],
    }
    target = registry_path / "loo_freeze.yaml"
    if target.exists():
        raise ValueError("leave-line-out już zamrożone")
    atomic_write_bytes(target, yaml.safe_dump(payload, sort_keys=False).encode())
    return payload


def main(argv=None):
    """Uruchamia interfejs CLI: Publikacja zweryfikowanego punktu operacyjnego M3 i rejestru prognoz OOS.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    layers = sub.add_parser("layers")
    for name in ["fit", "groups-report", "output", "snapshot"]:
        layers.add_argument("--" + name, type=Path, required=True)
    layers.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    predictions = sub.add_parser("predictions")
    predictions.add_argument("--registry", type=Path, required=True)
    predictions.add_argument("--artifact", type=Path, required=True)
    predictions.add_argument("--model-commit", required=True)
    args = parser.parse_args(argv)
    if args.command == "layers":
        freeze_layers(
            args.fit, args.groups_report, args.output, args.snapshot, args.config
        )
    else:
        freeze_predictions(args.registry, args.artifact, args.model_commit)


if __name__ == "__main__":
    main()
