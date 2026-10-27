"""Batch per route_id: stałe global/grupa, lokalna Optuna i jawny coverage."""

import argparse
import json
import logging
import traceback
from copy import deepcopy
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.fit import RouteSpace, fit_study
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.route_api import CalibrationAPI
from krakbus.calib.snapshot import create_snapshot, sha256
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.sim.params import load_sim_config, local_params

logger = logging.getLogger(__name__)


@dataclass
class _RouteContext:
    api: object
    sim_config: object
    routes: list

    def evaluate(self, config, seeds):
        """Ocenia model na jednej linii przez współdzielone API.

        Args:
            config: Konfiguracja ocenianego modelu.
            seeds: Różne nieujemne seedy replikacji.

        Returns:
            Średnie statystyki na wsparciu linii zapisanej w routes.
        """
        return self.api.evaluate(config, seeds, route_id=self.routes[0])


def fit_route(api, registry, route, output, raw, provenance, *, resume=False):
    """Dopasowuje jedną linię przy zamrożonych parametrach globalnych.

    Args:
        api: API kalibracji udostępniające konteksty, cele i ocenę replikacji.
        registry: Rejestr zamrożonych warstw globalnej, grupowej i lokalnych.
        route: Identyfikator dopasowywanej linii.
        output: Katalog docelowy artefaktów.
        raw: Ustawienia kalibracji z sekcjami fit, batch i sensitivity.
        provenance: Metadane pochodzenia danych i modeli.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.

    Returns:
        Rekord wyniku lub status braku aktywności albo zbyt małej próby.

    Raises:
        ValueError: Batch zmienił zamrożone parametry globalne.
    """
    route = str(route)
    require_loo_freeze(registry, [route])
    if route not in api.context.routes:
        return {
            "route_id": route,
            "status": "not_in_snapshot",
            "n_good": 0,
            "source": "group_only",
        }
    active_days = [
        day
        for day, net in api.context.networks.items()
        if net.trips.route_id.astype(str).eq(route).any()
    ]
    if not active_days:
        return {
            "route_id": route,
            "status": "inactive",
            "n_good": 0,
            "source": "group_only",
        }
    context = api.context_for(route)
    n = int(
        np.isfinite(
            context.support.observed.arr_delay_s.to_numpy(dtype=float, na_value=np.nan)
        ).sum()
    )
    config, origins = registry.resolve([route])
    result = {
        "route_id": route,
        "n_good": n,
        "active_days": len(active_days),
        "source": origins[route],
    }
    if n < raw["batch"]["min_observed_events"]:
        return {**result, "status": "low_n"}
    settings = deepcopy(raw["fit"])
    settings.pop("default_trials", None)
    # Każda linia ma osobne badanie; ten sam seed samplera odtwarza jej kolejne próby.
    settings["sampler_seed"] = raw["batch"]["sampler_seed"]
    # Statystyki korelacji są nieokreślone dla dokładnie deterministycznego resetu.
    settings["bounds"]["loop.delta_sd_s"]["low"] = raw["sensitivity"][
        "nondegenerate_delta_sd_floor_s"
    ]
    space = RouteSpace(route)
    config = space.apply(config, space.values(config))
    objective = api.objective(route_id=route, settings=raw["fit"])
    contract = {
        **provenance,
        "route": route,
        "parameter_space": "route",
        "sim_config": asdict(config),
        "global_group_hashes": registry.hashes,
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src").rglob("*.py"))
        },
    }
    fitted = fit_study(
        _RouteContext(api, config, [route]),
        objective,
        settings,
        contract,
        output,
        raw["batch"]["default_trials"],
        resume=resume,
        space=space,
    )
    model = load_sim_config(output / "best.yaml")
    if (
        asdict(model.model.u) != asdict(config.model.u)
        or model.model.gamma != config.model.gamma
        or model.model.day_effect_sd_s != config.model.day_effect_sd_s
    ):
        raise ValueError("batch zmienił zamrożone parametry globalne")
    payload = {
        "schema_version": 1,
        "route_id": route,
        "params": asdict(local_params(model.model, route)),
        "provenance": {
            "model_hashes": registry.hashes,
            "selection": "minimum training distance",
            "best_value": fitted["best_value"],
            "fit_prepared_sha256": sha256(output / "prepared/snapshot.json"),
        },
    }
    (output / "route.yaml").write_text(yaml.safe_dump(payload, sort_keys=False))
    return {**result, **fitted, "status": "ok", "source": "route"}


def record_failure(output: Path, route: str, exc: BaseException) -> dict:
    """Zapisuje przyczynę nieudanego dopasowania linii i zwraca jej wynik.

    Traceback trafia do `failures/route-<id>.json`, poza katalogiem fitu, aby
    istniejący plik nie blokował późniejszego `--resume` tej linii.

    Args:
        output: Katalog partii.
        route: Identyfikator linii.
        exc: Zgłoszony wyjątek.

    Returns:
        Wynik linii ze statusem `failed`, typem i treścią błędu oraz ścieżką pliku
        względem katalogu partii.
    """
    name = f"failures/route-{route}.json"
    record = {
        "route_id": route,
        "error_type": type(exc).__name__,
        "error": str(exc),
        "traceback": "".join(traceback.format_exception(exc)),
    }
    (output / "failures").mkdir(parents=True, exist_ok=True)
    (output / name).write_text(json.dumps(record, indent=2, ensure_ascii=False))
    return {
        "route_id": route,
        "status": "failed",
        "error_type": record["error_type"],
        "error": record["error"],
        "failure_file": name,
    }


def calibrate(
    snapshot,
    registry_path,
    routes,
    output,
    config=DEFAULT_CONFIG,
    *,
    resume=False,
    warm_starts=None,
    attempt="batch",
):
    """Kalibruje wskazane linie i utrwala zbiorczy raport z pochodzeniem.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        registry_path: Katalog rejestru zamrożonych warstw modeli.
        routes: Identyfikatory wybranych linii.
        output: Katalog docelowy artefaktów.
        config: Ścieżka głównej konfiguracji projektu.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.
        warm_starts: Opcjonalne warm-starty retry według linii; None to zwykły fit.
        attempt: Nazwa podejścia zapisywana w raporcie (`batch` lub `retry-NNN`).

    Returns:
        Raport zbiorczy statusów i wyników dopasowania linii.

    Raises:
        ValueError: Raport batch jest niezmienny; katalog istnieje; wymagane --resume.
    """
    registry = ModelRegistry.load(registry_path)
    routes = list(dict.fromkeys(map(str, routes)))
    require_loo_freeze(registry, routes)
    if (output / "report").exists():
        raise ValueError("raport batch jest niezmienny")
    if output.exists() and not resume:
        raise ValueError("katalog istnieje; wymagane --resume")
    raw = yaml.safe_load(config.read_text())["calibration"]
    output.mkdir(parents=True, exist_ok=True)
    provenance = {
        "schema_version": 1,
        "snapshot_sha256": sha256(snapshot / "snapshot.json"),
    }
    results = []
    with CalibrationAPI.from_snapshot(snapshot, workers=raw["batch"]["workers"]) as api:
        for route in routes:
            try:
                result = fit_route(
                    api,
                    registry,
                    route,
                    output / f"route-{route}",
                    raw,
                    provenance,
                    resume=(resume and (output / f"route-{route}/prepared").exists()),
                )
            except Exception as exc:
                # Ctrl+C (BaseException) nadal przerywa partię; inne błędy są danymi.
                logger.exception("linia %s: dopasowanie nieudane", route)
                result = record_failure(output, route, exc)
            results.append(result)
    sources = {
        "inputs/config.yaml": config,
        "inputs/global.yaml": registry_path / "global.yaml",
        "inputs/groups.yaml": registry_path / "groups.yaml",
        "inputs/training-snapshot.json": snapshot / "snapshot.json",
    }
    sources.update(
        {str(p.relative_to(output)): p for p in sorted(output.glob("failures/*.json"))}
    )
    for route in routes:
        folder = output / f"route-{route}"
        if folder.exists():
            sources.update(
                {
                    str(p.relative_to(output)): p
                    for p in folder.rglob("*")
                    if p.is_file()
                }
            )
    report = create_snapshot(
        output,
        "report",
        {
            "routes": routes,
            "model_hashes": registry.hashes,
            "results": results,
            "attempt": attempt,
        },
        {"coverage.parquet": pd.DataFrame(results)},
        sources,
    )
    pd.DataFrame(results).to_csv(output / "coverage.csv", index=False)
    return report


def main(argv=None):
    """Uruchamia interfejs CLI: Batch per route_id: stałe global/grupa, lokalna Optuna i jawny coverage.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ["snapshot", "registry", "output"]:
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--routes", nargs="+", required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    calibrate(
        args.snapshot,
        args.registry,
        args.routes,
        args.output,
        args.config,
        resume=args.resume,
    )


if __name__ == "__main__":
    main()
