"""Ocena budżetu i restartów B2 na calib, bez strojenia na valid."""

import argparse
import json
import logging
import tempfile
from contextlib import ExitStack
from dataclasses import asdict
from pathlib import Path

import numpy as np
import optuna
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import exclusive_run
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability_metrics import (  # public helpers for repeatable diagnostics
    additional_seed_diagnostics,
    budget_diagnostics,
    compatible_runs,
    incumbent_curve,
    parameter_diagnostics,
)
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.sim.params import load_sim_config

logger = logging.getLogger("assess_calibration")


def baseline_yaml(record):
    """Odtwarza konfigurację bazową YAML z kontraktu dopasowania.

    Args:
        record: Manifest źródłowego dopasowania.

    Returns:
        Tekst konfiguracji bazowej.
    """
    config = json.loads(json.dumps(record["contract"]["sim_config"]))
    config["periods"] = config["model"].pop("periods")
    return yaml.safe_dump(config, sort_keys=False)


def read_run(path: Path, work: Path):
    """Odczytuje fit korytarza i sprawdza zgodność eksportów z historią SQLite.

    Args:
        path: Ścieżka wejściowego lub chronionego artefaktu.
        work: Katalog roboczy wykresów i odtworzonych plików.

    Returns:
        Słownik kontraktu, modeli, prób, cech i krzywej najlepszego wyniku.

    Raises:
        ValueError: Diagnostyka wymaga wspólnego fitu korytarza; wybrany model niezgodny
            z SQLite; nieaktualny eksport wyniku; dokończ resume; baseline niezgodny z
            przygotowaniem i SQLite.
    """
    frozen = verify_snapshot(path / "prepared")
    record = frozen["metadata"]
    contract = record["contract"]
    if contract.get("stage") != CorridorSpace.stage:
        raise ValueError("diagnostyka wymaga wspólnego fitu korytarza")
    baseline_file = work / (path.name + "-baseline.yaml")
    baseline_file.write_text(baseline_yaml(record))
    baseline = load_sim_config(baseline_file)
    model = load_sim_config(path / "best.yaml")
    study = optuna.load_study(
        storage=f"sqlite:///{(path / 'study.sqlite3').resolve()}", study_name="pilot"
    )
    if asdict(
        CorridorSpace(tuple(contract["routes"])).apply(baseline, study.best_params)
    ) != asdict(model):
        raise ValueError("wybrany model niezgodny z SQLite")
    result = json.loads((path / "result.json").read_text())
    if (
        result["best_trial"] != study.best_trial.number
        or result["best_value"] != study.best_value
        or result["n_trials"] != len(study.trials)
    ):
        raise ValueError("nieaktualny eksport wyniku; dokończ resume")
    trials = pd.DataFrame(
        [
            {
                "number": t.number,
                "state": t.state.name,
                "value": t.value,
                "params": json.dumps(t.params, sort_keys=True),
            }
            for t in study.trials
        ]
    )
    # Skończony budżet i poprawny baseline są sprawdzane także dla historii z FAIL.
    curve = incumbent_curve(trials)
    features = pd.read_parquet(path / "prepared/objective.parquet").set_index("feature")
    baseline_summary = pd.read_parquet(path / "prepared/baseline.parquet").set_index(
        "feature"
    )
    expected_baseline = FrozenObjective(features).distance(baseline_summary)
    if (
        result["baseline_value"] != expected_baseline
        or study.trials[0].value != expected_baseline
        or study.trials[0].params
        != CorridorSpace(tuple(contract["routes"])).values(baseline)
    ):
        raise ValueError("baseline niezgodny z przygotowaniem i SQLite")
    return {
        "record": record,
        "model": model,
        "baseline": baseline,
        "trials": trials,
        "curve": curve,
        "features": features,
        "params": study.best_params,
        "result": result,
    }


def check_runtime(contract):
    """Sprawdza wersje bibliotek i skróty kodu względem kontraktu fitu.

    Args:
        contract: Utrwalony kontrakt danych, kodu i ustawień dopasowania.

    Raises:
        ValueError: Brak przypiętego runtime fitu; inne wersje bibliotek niż w ficie;
            runtime różni się od fitu: wskazanego elementu.
    """
    code = contract.get("code", {})
    required = {
        "src/krakbus/sim/model.py",
        "src/krakbus/sim/noise.py",
        "src/krakbus/calib/corridor.py",
        "src/krakbus/calib/summary.py",
    }
    if not required.issubset(code):
        raise ValueError("brak przypiętego runtime fitu")
    for name, checksum in code.items():
        if name in (
            "src/krakbus/calib/stability.py",
            "src/krakbus/calib/stability_metrics.py",
            "src/krakbus/calib/validation.py",
        ):
            continue  # diagnostyka nie jest zależnością generowania modeli
        p = ROOT / name
        if (
            not p.resolve().is_relative_to((ROOT / "src").resolve())
            or not p.is_file()
            or sha256(p) != checksum
        ):
            raise ValueError(f"runtime różni się od fitu: {name}")
    versions = {
        "optuna": optuna.__version__,
        "numpy": np.__version__,
        "pandas": pd.__version__,
    }
    if contract.get("versions") != versions:
        raise ValueError("inne wersje bibliotek niż w ficie")


def render_curve(curves, baseline, work, budgets, days):
    """Zapisuje wykresy najlepszego wyniku w funkcji budżetu prób.

    Args:
        curves: Krzywe najlepszych wyników kolejnych badań.
        baseline: Model lub wynik bazowy używany w porównaniu.
        work: Katalog roboczy wykresów i odtworzonych plików.
        budgets: Budżety prób porównywane na wspólnym zakresie historii.
        days: Daty dni; bootstrap dopuszcza powtórzenia.

    Returns:
        Mapowanie nazw wykresów na zapisane pliki.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(figsize=(8.2, 4.8), layout="constrained")
    for seed, curve in curves.items():
        ax.step(curve.trial, curve.best, where="post", label=f"sampler {seed}")
    ax.axhline(baseline, color="0.5", linestyle=":", label="baseline")
    for budget in budgets:
        ax.axvline(budget, color="0.8", linewidth=0.8)
    ax.set(
        xlabel="Łączny budżet prób (w tym baseline i FAIL)",
        ylabel="Najlepsza odległość d na calib [bezwymiarowa]",
        title="M3 B2: budżet i niezależne restarty Optuny",
    )
    ax.grid(axis="y", alpha=0.2)
    ax.legend(frameon=False)
    fig.suptitle(
        f"Źródło: Optuna; calib {days[0]}–{days[-1]} ({len(days)} dni)\nTe same wagi i seedy DES; rozrzut optymalizacji nie jest CI",
        fontsize=9,
    )
    files = {}
    for ext in ["png", "pdf"]:
        path = work / f"budget-curve.{ext}"
        fig.savefig(path, dpi=180)
        files[path.name] = path
    plt.close(fig)
    return files


def assess_runs(snapshot: Path, runs: list[Path], output: Path, options: dict):
    """Porównuje powtarzalność fitów na wspólnym kontrakcie i dodatkowych seedach.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        runs: Katalogi zakończonych fitów o wspólnym kontrakcie.
        output: Katalog docelowy artefaktów.
        options: Ustawienia projektu i progów diagnostycznych.

    Returns:
        Metadane utrwalonego raportu stabilności.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify lub nowego katalogu;
            powtórzone katalogi badań; inna migawka niż w badaniach; niepełny zestaw
            zaplanowanych samplerów; seedy oceny muszą być różne i rozłączne z seedami
            dopasowania; różny zamrożony objective; badania muszą mieć dokładnie
            zaplanowany końcowy budżet.
    """
    if output.exists():
        raise ValueError("raport jest niezmienny; użyj --verify lub nowego katalogu")
    if len({p.resolve() for p in runs}) != len(runs):
        raise ValueError("powtórzone katalogi badań")
    verify_snapshot(snapshot)
    with (
        ExitStack() as stack,
        tempfile.TemporaryDirectory(prefix="krakbus-stability-") as temporary,
    ):
        work = Path(temporary)
        for path in sorted(runs):
            stack.enter_context(exclusive_run(path))
        loaded = [read_run(path, work) for path in runs]
        compatible_runs([r["record"] for r in loaded])
        first = loaded[0]
        contract = first["record"]["contract"]
        check_runtime(contract)
        if contract["snapshot_sha256"] != sha256(snapshot / "snapshot.json"):
            raise ValueError("inna migawka niż w badaniach")
        sampler_seeds = [r["record"]["settings"]["sampler_seed"] for r in loaded]
        if set(sampler_seeds) != set(options["sampler_seeds"]):
            raise ValueError("niepełny zestaw zaplanowanych samplerów")
        evaluation_seeds = options["evaluation_seeds"]
        if (
            not evaluation_seeds
            or len(set(evaluation_seeds)) != len(evaluation_seeds)
            or set(evaluation_seeds) & set(first["record"]["settings"]["seeds"])
        ):
            raise ValueError(
                "seedy oceny muszą być różne i rozłączne z seedami dopasowania"
            )
        for other in loaded[1:]:
            if not first["features"].equals(other["features"]):
                raise ValueError("różny zamrożony objective")
        budgets, curves, diagnostics = options["trial_budgets"], {}, []
        for seed, item in zip(sampler_seeds, loaded):
            if len(item["curve"]) != max(budgets):
                raise ValueError(
                    "badania muszą mieć dokładnie zaplanowany końcowy budżet"
                )
            info = budget_diagnostics(item["curve"], budgets, options["late_window"])
            info |= {
                "sampler_seed": seed,
                "best_value": item["result"]["best_value"],
                "best_trial": item["result"]["best_trial"],
            }
            diagnostics.append(info)
            curves[seed] = item["curve"]
        parameters = parameter_diagnostics(
            [r["params"] for r in loaded],
            first["record"]["settings"]["bounds"],
            options["boundary_fraction"],
        )
        best_values = [r["result"]["best_value"] for r in loaded]
        spread = (max(best_values) - min(best_values)) / max(
            abs(min(best_values)), 1e-12
        )
        global_parameters = parameters.loc[parameters["global"]]
        flags = {
            "late_progress": any(
                d["late_relative_improvement"] > options["late_improvement_tol"]
                for d in diagnostics
            ),
            "restart_score_spread": spread > options["score_spread_tol"],
            "global_parameter_spread": bool(
                global_parameters.span_fraction.gt(
                    options["global_parameter_span_tol"]
                ).any()
            ),
            "global_parameter_boundary": bool(global_parameters.near_boundary.any()),
        }
        context = CalibrationContext.load(snapshot, list(contract["routes"]))
        objective = FrozenObjective(first["features"])

        def score_model(model):
            try:
                return objective.distance(
                    context.evaluate(model, evaluation_seeds)
                ), None
            except ValueError as error:
                return None, str(error)

        reference, baseline_invalid = score_model(first["baseline"])
        evaluations = []
        for seed, item in zip(sampler_seeds, loaded):
            score, invalid = score_model(item["model"])
            evaluations.append(
                {
                    "sampler_seed": seed,
                    "training_distance": item["result"]["best_value"],
                    "additional_seed_distance": score,
                    "additional_seed_baseline": reference,
                    "invalid": invalid,
                }
            )
        evaluation = pd.DataFrame(evaluations)
        extra = additional_seed_diagnostics(evaluations, reference)
        flags["additional_seed_ranking_change"] = bool(extra["rank_inversions"])
        flags["additional_seed_baseline_regression"] = extra[
            "selected_baseline_regression"
        ]
        flags["additional_seed_feature_loss"] = bool(
            baseline_invalid or any(e["invalid"] for e in evaluations)
        )
        # Rankingi raportujemy; nie zmieniamy modelu według nowych seedów.
        report = {
            "status": "needs_further_work"
            if any(flags.values())
            else "candidate_for_review",
            "flags": flags,
            "score_relative_spread": spread,
            "runs": diagnostics,
            "evaluation_seeds": evaluation_seeds,
            "additional_seed_baseline": reference,
            "additional_seed_results": evaluations,
            "freeze_performed": False,
            **extra,
            "additional_seed_baseline_invalid": baseline_invalid,
            "partition": "calib",
            "days": sorted(context.networks),
            "warning": "Optimization spread is not parameter uncertainty or convergence proof.",
        }
        tables = {"parameters.parquet": parameters, "evaluation.parquet": evaluation}
        sources = {"training-snapshot.json": snapshot / "snapshot.json"}
        for seed, path, item in zip(sampler_seeds, runs, loaded):
            tables[f"runs/{seed}/curve.parquet"] = item["curve"]
            tables[f"runs/{seed}/trials.parquet"] = item["trials"]
            for name, file in {
                "best.yaml": path / "best.yaml",
                "result.json": path / "result.json",
                "prepared.json": path / "prepared/snapshot.json",
                "objective.parquet": path / "prepared/objective.parquet",
            }.items():
                sources[f"runs/{seed}/{name}"] = file
        sources |= render_curve(
            curves,
            first["result"]["baseline_value"],
            work,
            budgets,
            sorted(context.networks),
        )
        metadata = {
            "report": report,
            "options": options,
            "contract": contract,
            "code": {
                str(p.relative_to(ROOT)): sha256(p)
                for p in sorted((ROOT / "src").rglob("*.py"))
            },
        }
        result = create_snapshot(output.parent, output.name, metadata, tables, sources)
        logger.info("diagnostyka %s: %s", result, report)
        return result


def main(argv=None):
    """Uruchamia interfejs CLI: Ocena budżetu i restartów B2 na calib, bez strojenia na valid.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--runs", type=Path, nargs="+")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        meta = verify_snapshot(args.output)
        logger.info("SHA poprawne: %s", meta["metadata"]["report"])
        return
    if args.snapshot is None or args.runs is None:
        parser.error("wymagane --snapshot oraz --runs")
    options = yaml.safe_load(args.config.read_text())["calibration"]["stability"]
    assess_runs(args.snapshot, args.runs, args.output, options)


if __name__ == "__main__":
    main()
