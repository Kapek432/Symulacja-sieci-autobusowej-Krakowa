"""Screening Morrisa na calib z trwałym checkpointem i frozen objective."""

import argparse
import hashlib
import json
import logging
import multiprocessing
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import exclusive_run
from krakbus.calib.sensitivity_design import (
    analyze_outputs,
    design,
    local_bounds,
    outputs,
    physical_values,
)
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.stability import check_runtime, read_run
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.observed.manifest import atomic_write_bytes

logger = logging.getLogger("screen_calibration")


def _digest(payload):
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, allow_nan=False).encode()
    ).hexdigest()


@dataclass
class ModelEvaluator:
    """Ocena punktu czułości z ustalonym wsparciem i seedami.

    Attributes:
        context: Kontekst symulacji i statystyk.
        baseline: Model stanowiący punkt odniesienia.
        bounds: Fizyczne granice zmienianych parametrów.
        names: Kolejność zmienianych parametrów w punkcie projektu.
        features: Zamrożona referencja, skale i wagi cech.
        seeds: Wspólne seedy replikacji dla wszystkich punktów.
        routes: Linie korytarza objęte oceną.
    """

    context: CalibrationContext
    baseline: object
    bounds: dict
    names: list
    features: pd.DataFrame
    seeds: list
    routes: tuple

    def __call__(self, point):
        """Ocenia punkt Morrisa po przeliczeniu go na fizyczne parametry korytarza.

        Args:
            point: Wektor współrzędnych [0, 1] w kolejności names.

        Returns:
            Wektor odległości, wkładów rodzin i podpisanych reszt cech.
        """
        model = CorridorSpace(self.routes).apply(
            self.baseline, physical_values(self.names, point, self.bounds)
        )
        return outputs(self.context.evaluate(model, self.seeds), self.features)[1]


def _initialize_evaluator(evaluator):
    global _worker_evaluator
    _worker_evaluator = evaluator


def _evaluate_worker(point):
    return _worker_evaluator(point)


def evaluate_project(x, output_names, evaluate, directory, *, executor=None):
    """Ocenia punkty projektu z trwałymi checkpointami i stałą kolejnością.

    Checkpointy zapisuje proces nadrzędny; kolejność ukończenia nie zmienia kolejności
    wierszy.

    Args:
        x: Macierz punktów projektu w kolejności oceny.
        output_names: Nazwy wyjść odpowiadające kolumnom wyników.
        evaluate: Funkcja oceniająca pojedynczy punkt projektu.
        directory: Katalog artefaktów eksperymentu.
        executor: Opcjonalny executor procesów; None oznacza ocenę sekwencyjną.

    Returns:
        Macierz wyników i błędy posortowane według numeru punktu.

    Raises:
        ValueError: Niezgodny lub uszkodzony checkpoint; niepoprawne wartości
            checkpoint; niekompletne wyjścia punktu.
    """
    # Błędy pozostają w przypisanych wierszach; usunięcie punktu zniszczyłoby trajektorię Morrisa.
    points = directory / "points"
    points.mkdir(parents=True, exist_ok=True)
    values = np.full((len(x), len(output_names)), np.nan)
    errors, pending = [], []

    def accept(i, payload):
        if payload["error"] is not None:
            errors.append({"point": i, "reason": payload["error"]})
        else:
            result = np.asarray(payload["values"], float)
            if result.shape != (len(output_names),) or not np.isfinite(result).all():
                raise ValueError("niepoprawne wartości checkpoint")
            values[i] = result

    for i, point in enumerate(x):
        path = points / f"{i:06d}.json"
        if not path.exists():
            pending.append(i)
            continue
        saved = json.loads(path.read_text())
        payload = saved["payload"]
        if (
            saved["sha256"] != _digest(payload)
            or payload["point"] != i
            or payload["coordinates"] != point.tolist()
            or payload["outputs"] != output_names
        ):
            raise ValueError("niezgodny lub uszkodzony checkpoint")
        accept(i, payload)

    def save(i, get_result):
        error, result = None, None
        try:
            evaluated = np.asarray(get_result(), float)
            if (
                evaluated.shape != (len(output_names),)
                or not np.isfinite(evaluated).all()
            ):
                raise ValueError("niekompletne wyjścia punktu")
            result = evaluated.tolist()
        except ValueError as exc:
            error = str(exc)
        payload = {
            "point": i,
            "coordinates": x[i].tolist(),
            "outputs": output_names,
            "values": result,
            "error": error,
        }
        atomic_write_bytes(
            points / f"{i:06d}.json",
            json.dumps(
                {"payload": payload, "sha256": _digest(payload)}, allow_nan=False
            ).encode(),
        )
        accept(i, payload)

    done = len(x) - len(pending)
    if executor is None:
        for i in pending:
            save(i, lambda i=i: evaluate(x[i]))
            done += 1
            if done % 8 == 0 or done == len(x):
                logger.info(
                    "Morris: %d/%d punktów, %d niepoprawnych", done, len(x), len(errors)
                )
    else:
        futures = {executor.submit(evaluate, x[i]): i for i in pending}
        try:
            for future in as_completed(futures):
                save(futures[future], future.result)
                done += 1
                if done % 8 == 0 or done == len(x):
                    logger.info(
                        "Morris: %d/%d punktów, %d niepoprawnych",
                        done,
                        len(x),
                        len(errors),
                    )
        finally:
            for future in futures:
                future.cancel()
    return values, sorted(errors, key=lambda item: item["point"])


def render_ranking(indices, features, work, *, scope="global"):
    """Zapisuje wykresy rankingu czułości funkcji celu i rodzin cech.

    Args:
        indices: Tabela indeksów czułości według parametru i wyjścia.
        features: Tabela cech indeksowana nazwą, ze skalami i wagami z calib.
        work: Katalog roboczy wykresów i odtworzonych plików.
        scope: Zakres screeningu global albo local.

    Returns:
        Mapowanie nazw artefaktów na pliki wykresów.
    """
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    scalar = indices.loc[indices.output.eq("distance")].set_index("parameter")
    feature = indices.loc[indices.output.str.startswith("feature/")].copy()
    feature["weight"] = feature.output.str.removeprefix("feature/").map(features.weight)
    influence = (feature.mu_star * feature.weight).groupby(feature.parameter).sum()
    names = influence.nlargest(18).index[::-1]
    fig, axes = plt.subplots(1, 2, figsize=(11, 6), layout="constrained", sharey=True)
    axes[0].barh(
        names,
        scalar.loc[names, "mu_star"],
        xerr=scalar.loc[names, "mu_star_conf"],
        capsize=2,
    )
    axes[0].set_xlabel("μ* odległości d [bezwymiarowe]")
    axes[1].barh(names, influence.loc[names], color="tab:orange")
    axes[1].set_xlabel("Suma wag × μ* cech standaryzowanych")
    for ax in axes:
        ax.grid(axis="x", alpha=0.2)
    fig.suptitle(
        f"Morris ({'lokalny' if scope == 'local' else 'globalny'}): 18 parametrów o największym wpływie na cechy\n"
        "Calib; stałe seedy DES; słupki błędu: 95% bootstrap μ*, nie CI parametrów",
        fontsize=10,
    )
    sources = {}
    for ext in ["png", "pdf"]:
        path = work / f"morris-ranking.{ext}"
        fig.savefig(path, dpi=180)
        sources[path.name] = path
    plt.close(fig)
    return sources


def evaluation_seeds(training, requested):
    """Weryfikuje dodatkowe seedy oceny rozłączne z seedami treningowymi.

    Args:
        training: Seedy użyte do dopasowania.
        requested: Żądane dodatkowe seedy oceny.

    Returns:
        Lista seedów oceny po sprawdzeniu unikalności i rozłączności.

    Raises:
        ValueError: Wymagane unikalne nieujemne całkowite seedy oceny; dodatkowe seedy
            muszą być rozłączne z treningiem.
    """
    seeds = training if requested is None else requested
    if (
        not seeds
        or any(type(seed) is not int or seed < 0 for seed in seeds)
        or len(set(seeds)) != len(seeds)
    ):
        raise ValueError("wymagane unikalne nieujemne całkowite seedy oceny")
    if requested is not None and set(seeds) & set(training):
        raise ValueError("dodatkowe seedy muszą być rozłączne z treningiem")
    return list(seeds)


def screen(snapshot, fit, directory, options, *, resume=False):
    """Przeprowadza globalny lub lokalny screening Morrisa na danych calib.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        fit: Katalog źródłowego dopasowania.
        directory: Katalog artefaktów eksperymentu.
        options: Ustawienia projektu i progów diagnostycznych.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.

    Returns:
        Ścieżka raportu czułości z kompletnym projektem i checkpointami.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify lub nowego katalogu; katalog
            istnieje; wymagane jawne --resume; brak prepared do wznowienia; inna migawka
            niż w ficie; nieznany scope; niezgodna przestrzeń parametrów; workers musi
            być dodatnią liczbą całkowitą; score środka różni się od wybranego trialu.
    """
    report_path = directory / "report"
    if report_path.exists():
        raise ValueError("raport jest niezmienny; użyj --verify lub nowego katalogu")
    if directory.exists() and not resume:
        raise ValueError("katalog istnieje; wymagane jawne --resume")
    if resume and not (directory / "prepared").exists():
        raise ValueError("brak prepared do wznowienia")
    with (
        exclusive_run(directory),
        exclusive_run(fit),
        tempfile.TemporaryDirectory(prefix="krakbus-morris-") as tmp,
    ):
        work = Path(tmp)
        verify_snapshot(snapshot)
        item = read_run(fit, work)
        record = item["record"]
        training_seeds = record["settings"]["seeds"]
        seeds = evaluation_seeds(training_seeds, options.get("evaluation_seeds"))
        contract = record["contract"]
        check_runtime(contract)
        if contract["snapshot_sha256"] != sha256(snapshot / "snapshot.json"):
            raise ValueError("inna migawka niż w ficie")
        context = CalibrationContext.load(snapshot, contract["routes"])
        global_bounds = record["settings"]["bounds"]
        scope = options.get("scope", "global")
        if scope not in ("global", "local"):
            raise ValueError("nieznany scope")
        center, anchor_distance, anchor_summary = None, None, None
        training_anchor_distance = None
        bounds = global_bounds
        if scope == "local":
            center = item["params"]
            bounds = local_bounds(
                global_bounds, center, options["local_radius_fraction"]
            )
            anchor_summary = context.evaluate(item["model"], training_seeds)
            training_anchor_distance = float(
                outputs(anchor_summary, item["features"])[1][0]
            )
            if not np.isclose(
                training_anchor_distance,
                item["result"]["best_value"],
                rtol=1e-12,
                atol=1e-12,
            ):
                raise ValueError("score środka różni się od wybranego trialu")
            if seeds != training_seeds:
                anchor_summary = context.evaluate(item["model"], seeds)
            anchor_distance = float(outputs(anchor_summary, item["features"])[1][0])
        names, x = design(bounds, options)
        space = CorridorSpace(tuple(contract["routes"]))
        if set(names) != set(space.values(item["baseline"])):
            raise ValueError("niezgodna przestrzeń parametrów")
        features = item["features"]
        output_names, _ = outputs(features[["value"]], features)
        metadata = {
            "options": options,
            "fit_contract": contract,
            "fit_prepared_sha256": sha256(fit / "prepared/snapshot.json"),
            "fit_best_sha256": sha256(fit / "best.yaml"),
            "seeds": seeds,
            "training_seeds": training_seeds,
            "training_anchor_distance": training_anchor_distance,
            "bounds": bounds,
            "global_bounds": global_bounds,
            "scope": scope,
            "center": center,
            "anchor_distance": anchor_distance,
            "code": {
                str(p.relative_to(ROOT)): sha256(p)
                for p in sorted((ROOT / "src").rglob("*.py"))
            },
            "versions": {
                k: version(k) for k in ["SALib", "scipy", "numpy", "pandas", "optuna"]
            },
        }
        sources = {
            "baseline.yaml": work / (fit.name + "-baseline.yaml"),
            "fit-best.yaml": fit / "best.yaml",
            "fit-result.json": fit / "result.json",
            "fit-prepared.json": fit / "prepared/snapshot.json",
            "training-snapshot.json": snapshot / "snapshot.json",
            "objective.parquet": fit / "prepared/objective.parquet",
        }
        tables = {"design.parquet": pd.DataFrame(x, columns=names)}
        if anchor_summary is not None:
            tables["anchor.parquet"] = anchor_summary.rename_axis(
                "feature"
            ).reset_index()
        # create_snapshot compares all metadata/table/source hashes on resume.
        create_snapshot(directory, "prepared", metadata, tables, sources)

        evaluator = ModelEvaluator(
            context,
            item["baseline"],
            bounds,
            names,
            features,
            seeds,
            tuple(contract["routes"]),
        )
        workers = options.get("workers", 1)
        if not isinstance(workers, int) or workers < 1:
            raise ValueError("workers musi być dodatnią liczbą całkowitą")
        if workers == 1:
            y, errors = evaluate_project(x, output_names, evaluator, directory)
        else:
            with ProcessPoolExecutor(
                max_workers=workers,
                mp_context=multiprocessing.get_context("spawn"),
                initializer=_initialize_evaluator,
                initargs=(evaluator,),
            ) as pool:
                y, errors = evaluate_project(
                    x, output_names, _evaluate_worker, directory, executor=pool
                )
        indices = pd.DataFrame(
            columns=["parameter", "output", "mu", "mu_star", "sigma", "mu_star_conf"]
        )
        figures = {}
        if not errors:
            indices = analyze_outputs(names, x, y, output_names, options)
            figures = render_ranking(indices, features, work, scope=scope)
        physical = pd.DataFrame([physical_values(names, point, bounds) for point in x])
        report = {
            "status": "incomplete_features" if errors else "screening_complete",
            "partition": "calib",
            "scope": scope,
            "days": sorted(context.networks),
            "points": len(x),
            "invalid_points": errors,
            "parameters": len(names),
            "trajectories": options["trajectories"],
            "freeze_performed": False,
            "warning": f"{scope.capitalize()} sensitivity under chosen bounds; not parameter CI or proof of identifiability.",
            "mu_star_conf": "Bootstrap half-width across Morris trajectories, not data or parameter uncertainty.",
        }
        checkpoint_sources = {
            f"points/{p.name}": p for p in sorted((directory / "points").glob("*.json"))
        }
        create_snapshot(
            directory,
            "report",
            {"report": report, **metadata},
            {
                **tables,
                "physical.parquet": physical,
                "evaluations.parquet": pd.DataFrame(y, columns=output_names),
                "indices.parquet": indices,
            },
            {
                **figures,
                **checkpoint_sources,
                **{f"inputs/{k}": v for k, v in sources.items()},
                "prepared.json": directory / "prepared/snapshot.json",
            },
        )
        logger.info("Raport Morrisa: %s (%s)", report_path, report["status"])
        return report_path


def main(argv=None):
    """Uruchamia interfejs CLI: Screening Morrisa na calib z trwałym checkpointem i frozen objective.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--fit", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--scope", choices=["global", "local"], default="global")
    parser.add_argument("--evaluation-seeds", type=int, nargs="+")
    parser.add_argument("--verify", action="store_true")
    args = parser.parse_args(argv)
    setup_logging()
    if args.verify:
        meta = verify_snapshot(args.output / "report")
        logger.info("SHA poprawne: %s", meta["metadata"]["report"])
        return
    if args.snapshot is None or args.fit is None:
        parser.error("wymagane --snapshot i --fit")
    options = yaml.safe_load(args.config.read_text())["calibration"]["sensitivity"]
    options = {**options, "scope": args.scope}
    if args.evaluation_seeds is not None:
        options["evaluation_seeds"] = args.evaluation_seeds
    screen(args.snapshot, args.fit, args.output, options, resume=args.resume)


if __name__ == "__main__":
    main()
