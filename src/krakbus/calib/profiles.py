"""Lokalne profile funkcji celu z ograniczoną reoptymalizacją nuisance; bez CI."""

import argparse
import json
import logging
import multiprocessing
import tempfile
from concurrent.futures import ProcessPoolExecutor
from copy import deepcopy
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import exclusive_run, fit_study
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability import check_runtime, read_run
from krakbus.calib.stability_metrics import budget_diagnostics, incumbent_curve
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.sim.params import load_sim_config

logger = logging.getLogger("profile_calibration")


@dataclass(frozen=True)
class FixedSpace:
    """Przestrzeń parametrów profilu z jedną współrzędną ustaloną.

    Attributes:
        parent: Pełna przestrzeń parametrów korytarza.
        parameter: Nazwa ustalonego parametru.
        fixed_value: Fizyczna wartość ustalonego parametru.
        stage: Identyfikator warunkowego etapu profilowania.
    """

    parent: CorridorSpace
    parameter: str
    fixed_value: float
    stage = "conditional-profile-provisional"

    def values(self, config):
        """Odczytuje wartości parametrów aktywnych w tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.

        Returns:
            Słownik nazw i fizycznych wartości parametrów.

        Raises:
            ValueError: Nieznany lub niepoprawny parametr profilu.
        """
        values = self.parent.values(config)
        if self.parameter not in values or not np.isfinite(self.fixed_value):
            raise ValueError("nieznany lub niepoprawny parametr profilu")
        return {k: v for k, v in values.items() if k != self.parameter}

    def apply(self, config, values):
        """Tworzy konfigurację z wartościami parametrów tej przestrzeni.

        Args:
            config: Konfiguracja symulacji z parametrami modelu.
            values: Słownik parametrów przestrzeni nadrzędnej bez parametru
                utrzymywanego na stałej wartości w tym profilu.

        Returns:
            Konfiguracja z zastosowanymi parametrami przestrzeni.

        Raises:
            ValueError: Niezgodne parametry nuisance.
        """
        if set(values) != set(self.values(config)):
            raise ValueError("niezgodne parametry nuisance")
        return self.parent.apply(config, {**values, self.parameter: self.fixed_value})


def _initialize(
    context,
    base,
    objective,
    settings,
    contract,
    directory,
    late_window,
    boundary_fraction,
):
    global _state
    setup_logging()
    _state = (
        context,
        base,
        objective,
        settings,
        contract,
        Path(directory),
        late_window,
        boundary_fraction,
    )


def _run_cell(cell):
    (
        context,
        base,
        objective,
        original_settings,
        original_contract,
        directory,
        late_window,
        boundary_fraction,
    ) = _state
    space = FixedSpace(
        CorridorSpace(tuple(original_contract["routes"])),
        cell["parameter"],
        cell["fixed_value"],
    )
    baseline = space.apply(base, space.values(base))
    context.sim_config = baseline
    settings = deepcopy(original_settings)
    settings["bounds"].pop(cell["parameter"])
    settings["sampler_seed"] = cell["sampler_seed"]
    contract = {
        **original_contract,
        "stage": space.stage,
        "sim_config": asdict(baseline),
        "profile": cell,
    }
    out = directory / "jobs" / cell["id"]
    result = fit_study(
        context,
        objective,
        settings,
        contract,
        out,
        cell["trials"],
        resume=(out / "prepared").exists(),
        space=space,
    )
    stored = verify_snapshot(out / "prepared")["metadata"]
    if stored != json.loads(json.dumps({"settings": settings, "contract": contract})):
        raise ValueError("zmieniony kontrakt joba profilu")
    study = optuna.load_study(
        storage=f"sqlite:///{(out / 'study.sqlite3').resolve()}", study_name="pilot"
    )
    model = load_sim_config(out / "best.yaml")
    initial = pd.read_parquet(out / "prepared/baseline.parquet").set_index("feature")
    if (
        result["best_value"] != study.best_value
        or result["best_trial"] != study.best_trial.number
        or result["n_trials"] != len(study.trials)
        or asdict(model) != asdict(space.apply(baseline, study.best_params))
        or study.trials[0].params != space.values(baseline)
        or result["baseline_value"] != objective.distance(initial)
        or study.trials[0].value != result["baseline_value"]
    ):
        raise ValueError("niezgodne modele/SQLite/baseline profilu")
    trials = pd.DataFrame(
        [
            {"number": t.number, "state": t.state.name, "value": t.value}
            for t in study.trials
        ]
    )
    diagnostics = budget_diagnostics(
        incumbent_curve(trials), [cell["trials"]], late_window
    )
    near = []
    for name, b in settings["bounds"].items():
        value = study.best_params[name]
        low, high = b["low"], b["high"]
        if b.get("log", False):
            low, high, value = np.log([low, high, value])
        position = (value - low) / (high - low)
        if min(position, 1 - position) <= boundary_fraction:
            near.append(name)
    row = {
        **cell,
        **result,
        "late_relative_improvement": diagnostics["late_relative_improvement"],
        "failed_trials": int(trials.state.eq("FAIL").sum()),
        "near_bounds": json.dumps(near),
    }
    logger.info(
        "Profil %s: %s=%g, best=%g, start=%g",
        cell["id"],
        cell["parameter"],
        cell["fixed_value"],
        result["best_value"],
        result["baseline_value"],
    )
    return row


def _render(table, cells, parameter, source_score, work):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8.5, 5), layout="constrained")
    ax.plot(
        table.fixed_value,
        table.baseline_value,
        "--o",
        color="0.5",
        label="Bez dopasowania pozostałych parametrów",
    )
    for seed, group in cells.groupby("restart_seed"):
        group = group.sort_values("fixed_value")
        ax.plot(
            group.fixed_value,
            group.best_value,
            "o:",
            label=f"Reoptymalizacja, restart {seed}",
        )
    ax.plot(
        table.fixed_value,
        table.profile_value,
        "k-",
        label="Minimum ograniczonych restartów",
    )
    ax.axhline(source_score, color="0.7", linewidth=0.8, label="Źródłowy best")
    ax.set(
        xlabel=parameter,
        ylabel="Odległość d na calib [bezwymiarowa]",
        title="Pilotaż lokalnego profilu funkcji celu",
    )
    ax.grid(alpha=0.2)
    ax.legend(frameon=False, fontsize=8)
    fig.suptitle(
        "Stałe seedy DES; pozostałe parametry dopasowane w ograniczonym budżecie\n"
        "To nie profil likelihood ani przedział ufności parametrów",
        fontsize=9,
    )
    sources = {}
    for ext in ["png", "pdf"]:
        path = work / f"profile.{ext}"
        fig.savefig(path, dpi=180)
        sources[path.name] = path
    plt.close(fig)
    return sources


def profile(snapshot, source_fit, directory, parameter, options, *, resume=False):
    """Wyznacza lokalny profil celu z reoptymalizacją pozostałych parametrów.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        source_fit: Katalog źródłowego dopasowania.
        directory: Katalog artefaktów eksperymentu.
        parameter: Nazwa parametru globalnego badanego profilem.
        options: Ustawienia projektu i progów diagnostycznych.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.

    Returns:
        Ścieżka raportu profilu; wyniki nie stanowią przedziału ufności parametru.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify lub nowego katalogu; wymagane
            jawne --resume; brak przygotowania do resume; niepoprawny projekt profilu;
            inna migawka źródłowa; profil wymaga parametru globalnego; kolizja seedów
            samplera; różne baseline przy tej samej wartości profilu.
    """
    # Płaski profil może wynikać z kompensacji przez pozostałe parametry.
    # Ograniczony budżet i losowość optymalizacji nie pozwalają traktować profilu jako CI.
    report_path = directory / "report"
    if report_path.exists():
        raise ValueError("raport jest niezmienny; użyj --verify lub nowego katalogu")
    if directory.exists() and not resume:
        raise ValueError("wymagane jawne --resume")
    if resume and not (directory / "prepared").exists():
        raise ValueError("brak przygotowania do resume")
    if (
        not options["restart_seeds"]
        or len(set(options["restart_seeds"])) != len(options["restart_seeds"])
        or any(type(s) is not int or s < 0 for s in options["restart_seeds"])
        or not 0 < options["late_window"] < options["trials"]
        or options["workers"] < 1
        or not 0 <= options["boundary_fraction"] < 0.5
        or not np.isfinite(options["late_improvement_tol"])
        or options["late_improvement_tol"] < 0
    ):
        raise ValueError("niepoprawny projekt profilu")
    with (
        exclusive_run(directory),
        tempfile.TemporaryDirectory(prefix="krakbus-profile-") as tmp,
    ):
        work = Path(tmp)
        with exclusive_run(source_fit):
            item = read_run(source_fit, work)
            parent = item["record"]["contract"]
            check_runtime(parent)
            verify_snapshot(snapshot)
            if sha256(snapshot / "snapshot.json") != parent["snapshot_sha256"]:
                raise ValueError("inna migawka źródłowa")
            settings = deepcopy(item["record"]["settings"])
            bounds = settings["bounds"]
            if (
                parameter not in ["u.sigma_s", "u.rho", "day_effect_sd_s"]
                or parameter not in bounds
            ):
                raise ValueError("profil wymaga parametru globalnego")
            fixed_values = sorted(
                {
                    bounds[parameter]["low"],
                    item["params"][parameter],
                    bounds[parameter]["high"],
                }
            )
            cells = []
            for i, value in enumerate(fixed_values):
                for seed in options["restart_seeds"]:
                    sampler = int(
                        np.random.SeedSequence([seed, i]).generate_state(1)[0]
                    )
                    cells.append(
                        {
                            "id": f"g{i}-r{seed}",
                            "parameter": parameter,
                            "fixed_value": float(value),
                            "grid_index": i,
                            "restart_seed": seed,
                            "sampler_seed": sampler,
                            "trials": options["trials"],
                        }
                    )
            if len({c["sampler_seed"] for c in cells}) != len(cells):
                raise ValueError("kolizja seedów samplera")
            excluded = pd.read_parquet(
                source_fit / "prepared/excluded.parquet"
            ).set_index("feature")
            objective = FrozenObjective(item["features"], excluded)
            base = item["model"]
            contract = {
                "schema_version": 1,
                "routes": parent["routes"],
                "snapshot_sha256": parent["snapshot_sha256"],
                "source_prepared_sha256": sha256(source_fit / "prepared/snapshot.json"),
                "source_best_sha256": sha256(source_fit / "best.yaml"),
                "source_config": asdict(base),
                "source_bounds": bounds,
                "sampler_seed_scheme": "SeedSequence[SeedSequence[restart,grid],trial]",
                "day_seed_scheme": "SeedSequence[replication_seed,YYYYMMDD]",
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
            sources = {
                "source-best.yaml": source_fit / "best.yaml",
                "source-prepared.json": source_fit / "prepared/snapshot.json",
                "objective.parquet": source_fit / "prepared/objective.parquet",
                "excluded.parquet": source_fit / "prepared/excluded.parquet",
                "training-snapshot.json": snapshot / "snapshot.json",
            }
            prepared = create_snapshot(
                directory,
                "prepared",
                {
                    "contract": contract,
                    "settings": settings,
                    "options": options,
                    "parameter": parameter,
                },
                {"grid.parquet": pd.DataFrame(cells)},
                sources,
            )
        context = CalibrationContext.load(snapshot, parent["routes"])
        args = (
            context,
            base,
            objective,
            settings,
            contract,
            directory,
            options["late_window"],
            options["boundary_fraction"],
        )
        if options["workers"] == 1:
            _initialize(*args)
            rows = [_run_cell(cell) for cell in cells]
        else:
            with ProcessPoolExecutor(
                max_workers=options["workers"],
                mp_context=multiprocessing.get_context("spawn"),
                initializer=_initialize,
                initargs=args,
            ) as pool:
                rows = list(pool.map(_run_cell, cells))
        results = pd.DataFrame(rows)
        grouped = []
        for value, group in results.groupby("fixed_value", sort=True):
            if group.baseline_value.nunique() != 1:
                raise ValueError("różne baseline przy tej samej wartości profilu")
            grouped.append(
                {
                    "fixed_value": value,
                    "profile_value": float(group.best_value.min()),
                    "restart_max": float(group.best_value.max()),
                    "baseline_value": float(group.baseline_value.iloc[0]),
                }
            )
        table = pd.DataFrame(grouped)
        report = {
            "status": "pilot_complete",
            "partition": "calib",
            "days": sorted(context.networks),
            "parameter": parameter,
            "source_score": item["result"]["best_value"],
            "freeze_performed": False,
            "limited_optimization": True,
            "late_progress": bool(
                results.late_relative_improvement.gt(
                    options["late_improvement_tol"]
                ).any()
            ),
            "warning": "Sparse local objective profile with finite nuisance optimization; not likelihood, CI or identifiability proof.",
        }
        artifacts = {
            f"prepared/{name}": prepared / name
            for name in verify_snapshot(prepared)["files"]
        }
        artifacts["prepared/snapshot.json"] = prepared / "snapshot.json"
        for cell in cells:
            job = directory / "jobs" / cell["id"]
            for name in [
                "best.yaml",
                "result.json",
                "study.sqlite3",
                "trials.parquet",
                "comparison.parquet",
                "prepared/snapshot.json",
                "prepared/objective.parquet",
                "prepared/baseline.parquet",
                "prepared/excluded.parquet",
            ]:
                artifacts[f"jobs/{cell['id']}/{name}"] = job / name
        figures = _render(table, results, parameter, item["result"]["best_value"], work)
        create_snapshot(
            directory,
            "report",
            {"report": report, "options": options, "contract": contract},
            {"profile.parquet": table, "cells.parquet": results},
            artifacts | figures,
        )
        logger.info(
            "Profil zapisany: %s\n%s", report_path, table.to_string(index=False)
        )
        return report_path


def main(argv=None):
    """Uruchamia interfejs CLI: Lokalne profile funkcji celu z ograniczoną reoptymalizacją nuisance; bez CI.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--fit", type=Path)
    parser.add_argument(
        "--parameter", choices=["u.sigma_s", "u.rho", "day_effect_sd_s"]
    )
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        logger.info(
            "SHA poprawne: %s",
            verify_snapshot(args.output / "report")["metadata"]["report"],
        )
        return
    if args.snapshot is None or args.fit is None or args.parameter is None:
        parser.error("wymagane --snapshot, --fit i --parameter")
    options = yaml.safe_load(args.config.read_text())["calibration"]["profiles"]
    profile(
        args.snapshot,
        args.fit,
        args.output,
        args.parameter,
        options,
        resume=args.resume,
    )


if __name__ == "__main__":
    main()
