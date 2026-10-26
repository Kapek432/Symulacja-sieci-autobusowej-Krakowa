"""Warunkowy Sobol na parametrach wybranych z kompletnego Morrisa."""

import argparse
import logging
import multiprocessing
import tempfile
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.corridor import CorridorSpace
from krakbus.calib.fit import exclusive_run
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.sensitivity import evaluate_project
from krakbus.calib.sensitivity_design import outputs, physical_values
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.sobol import analyze_outputs, design
from krakbus.calib.stability import check_runtime, read_run
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging

logger = logging.getLogger("screen_sobol")


def select_parameters(indices, features, bounds, top_k, mandatory):
    """Wybiera parametry Sobola z ważonych efektów Morrisa i listy obowiązkowej.

    Args:
        indices: Tabela indeksów czułości według parametru i wyjścia.
        features: Tabela cech indeksowana nazwą, ze skalami i wagami z calib.
        bounds: Granice low/high parametrów i opcjonalna flaga log.
        top_k: Liczba czołowych parametrów rankingu.
        mandatory: Nazwy parametrów obowiązkowo objętych analizą.

    Returns:
        Posortowane wybrane nazwy i pełny ranking z flagami wyboru.

    Raises:
        ValueError: Niepoprawny wybór parametrów Sobola; niepełny ranking parametrów;
            brak poprawnych efektów cech.
    """
    if type(top_k) is not int or top_k < 1 or set(mandatory) - set(bounds):
        raise ValueError("niepoprawny wybór parametrów Sobola")
    if (
        set(indices.parameter) != set(bounds)
        or indices.duplicated(["parameter", "output"]).any()
    ):
        raise ValueError("niepełny ranking parametrów")
    feature = indices.loc[indices.output.str.startswith("feature/")].copy()
    feature["weight"] = feature.output.str.removeprefix("feature/").map(features.weight)
    if (
        feature.empty
        or not np.isfinite(feature[["weight", "mu_star"]].to_numpy(float)).all()
    ):
        raise ValueError("brak poprawnych efektów cech")
    ranked = (
        (feature.mu_star * feature.weight)
        .groupby(feature.parameter)
        .sum()
        .rename("influence")
        .reset_index()
    )
    ranked = ranked.sort_values(
        ["influence", "parameter"], ascending=[False, True]
    ).reset_index(drop=True)
    # Wybór bazuje na czułości cech z wagami celu, nie na późniejszych indeksach Sobola.
    chosen = set(ranked.parameter.head(top_k)) | set(mandatory)
    ranked["selected"] = ranked.parameter.isin(chosen)
    ranked["mandatory"] = ranked.parameter.isin(mandatory)
    return sorted(chosen), ranked


@dataclass
class ConditionalEvaluator:
    """Ocena podzbioru parametrów z pozostałymi wartościami ustalonymi.

    Attributes:
        context: Kontekst symulacji i statystyk.
        baseline: Model stanowiący punkt odniesienia.
        bounds: Fizyczne granice zmienianych parametrów.
        names: Kolejność zmienianych parametrów w punkcie projektu.
        features: Zamrożona referencja, skale i wagi cech.
        seeds: Wspólne seedy replikacji dla wszystkich punktów.
        routes: Linie korytarza objęte oceną.
    """

    context: object
    baseline: object
    bounds: dict
    names: list
    features: pd.DataFrame
    seeds: list
    routes: tuple

    def __call__(self, point):
        """Ocenia punkt Sobola przy pozostałych parametrach ustalonych w baseline.

        Args:
            point: Współrzędne [0, 1] wybranego podzbioru parametrów w kolejności names.

        Returns:
            Wektor odległości, wkładów rodzin i podpisanych reszt cech.
        """
        space = CorridorSpace(self.routes)
        values = space.values(self.baseline)
        # Niewybrane współrzędne pozostają w baseline, więc indeksy mają sens warunkowy.
        values.update(physical_values(self.names, point, self.bounds))
        model = space.apply(self.baseline, values)
        return outputs(self.context.evaluate(model, self.seeds), self.features)[1]


def _initialize(evaluator):
    global _evaluator
    _evaluator = evaluator


def _evaluate(point):
    return _evaluator(point)


def _render(indices, directory):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    scalar = indices.loc[indices.output.eq("distance")].sort_values("ST")
    fig, ax = plt.subplots(figsize=(9, 5), layout="constrained")
    y = np.arange(len(scalar))
    ax.barh(y - 0.16, scalar.S1, height=0.3, xerr=scalar.S1_conf, label="S1")
    ax.barh(y + 0.16, scalar.ST, height=0.3, xerr=scalar.ST_conf, label="ST")
    ax.set(
        yticks=y,
        yticklabels=scalar.parameter,
        xlabel="Indeks wariancji d, warunkowo względem stałych parametrów",
    )
    ax.legend()
    fig.suptitle(
        "Sobol: wybrany podzbiór, pozostałe parametry ustalone\n95% bootstrap estymatora; nie CI parametrów ani niepewność danych",
        fontsize=10,
    )
    files = {}
    for ext in ["png", "pdf"]:
        path = directory / f"sobol.{ext}"
        fig.savefig(path, dpi=170)
        files[path.name] = path
    plt.close(fig)
    return files


def screen(snapshot, fit, morris, directory, config_path, *, resume=False):
    """Utrwala warunkową analizę Sobola na podzbiorze parametrów Morrisa.

    Args:
        snapshot: Ścieżka utrwalonej migawki danych.
        fit: Katalog źródłowego dopasowania.
        morris: Katalog zakończonego raportu Morrisa.
        directory: Katalog artefaktów eksperymentu.
        config_path: Ścieżka pliku konfiguracji eksperymentu.
        resume: Czy jawnie wznowić zgodny, wcześniej przygotowany eksperyment.

    Returns:
        Ścieżka ukończonego raportu Sobola.

    Raises:
        ValueError: Raport jest niezmienny; użyj --verify; wymagane jawne --resume; brak
            prepared do wznowienia; niepoprawna liczba workerów; inna migawka fitu;
            wymagany kompletny Morris; inne seedy Morrisa i Sobola; źródłowy best nie
            odtwarza score.
    """
    if (directory / "report").exists():
        raise ValueError("raport jest niezmienny; użyj --verify")
    if directory.exists() and not resume:
        raise ValueError("wymagane jawne --resume")
    if resume and not (directory / "prepared").exists():
        raise ValueError("brak prepared do wznowienia")
    options = yaml.safe_load(config_path.read_text())["calibration"]["sobol"]
    if type(options["workers"]) is not int or options["workers"] < 1:
        raise ValueError("niepoprawna liczba workerów")
    with (
        exclusive_run(directory),
        tempfile.TemporaryDirectory(prefix="krakbus-sobol-") as tmp,
    ):
        work = Path(tmp)
        with exclusive_run(fit):
            item = read_run(fit, work)
            parent = item["record"]["contract"]
            check_runtime(parent)
            verify_snapshot(snapshot)
            if sha256(snapshot / "snapshot.json") != parent["snapshot_sha256"]:
                raise ValueError("inna migawka fitu")
            source = verify_snapshot(morris)["metadata"]
            if (
                source["report"]["status"] != "screening_complete"
                or source["report"]["invalid_points"]
            ):
                raise ValueError("wymagany kompletny Morris")
            features = pd.read_parquet(morris / "objective.parquet").set_index(
                "feature"
            )
            pd.testing.assert_frame_equal(features, item["features"], check_exact=True)
            selected, ranking = select_parameters(
                pd.read_parquet(morris / "indices.parquet"),
                features,
                source["bounds"],
                options["top_k"],
                options["mandatory"],
            )
            bounds = {name: source["bounds"][name] for name in selected}
            names, x = design(bounds, options)
            seeds = item["record"]["settings"]["seeds"]
            if seeds != source["seeds"]:
                raise ValueError("inne seedy Morrisa i Sobola")
            context = CalibrationContext.load(snapshot, parent["routes"])
            base = item["model"]
            anchor = context.evaluate(base, seeds)
            if not np.isclose(
                FrozenObjective(features).distance(anchor),
                item["result"]["best_value"],
                rtol=0,
                atol=1e-10,
            ):
                raise ValueError("źródłowy best nie odtwarza score")
            metadata = {
                "scope": "conditional-positive-domain",
                "options": options,
                "names": names,
                "bounds": bounds,
                "fixed_parameters": {
                    k: v for k, v in item["params"].items() if k not in selected
                },
                "source_fit_sha256": sha256(fit / "prepared/snapshot.json"),
                "source_best_sha256": sha256(fit / "best.yaml"),
                "source_morris_sha256": sha256(morris / "snapshot.json"),
                "training_snapshot_sha256": parent["snapshot_sha256"],
                "seeds": seeds,
                "days": sorted(context.networks),
                "source_score": item["result"]["best_value"],
                "versions": {
                    k: version(k)
                    for k in ["SALib", "scipy", "numpy", "pandas", "optuna"]
                },
                "code": {name: sha256(ROOT / name) for name in parent["code"]}
                | {
                    str(p.relative_to(ROOT)): sha256(p)
                    for p in [Path(__file__), Path(__file__).with_name("sobol.py")]
                },
                "warning": "Conditional independent uniform/log-coordinate input distribution with other parameters fixed; estimator bootstrap is not data uncertainty, parameter CI, or joint identifiability.",
            }
            sources = {
                "config.yaml": config_path,
                "model.yaml": fit / "best.yaml",
                "fit-prepared.json": fit / "prepared/snapshot.json",
                "morris.json": morris / "snapshot.json",
                "training-snapshot.json": snapshot / "snapshot.json",
                "objective.parquet": morris / "objective.parquet",
                "sobol.py": Path(__file__).with_name("sobol.py"),
                "sobol_report.py": Path(__file__),
            }
            tables = {
                "design.parquet": pd.DataFrame(x, columns=names),
                "selection.parquet": ranking,
                "physical.parquet": pd.DataFrame(
                    [physical_values(names, point, bounds) for point in x]
                ),
            }
            prepared = create_snapshot(directory, "prepared", metadata, tables, sources)
        output_names, _ = outputs(features[["value"]], features)
        evaluator = ConditionalEvaluator(
            context, base, bounds, names, features, seeds, tuple(parent["routes"])
        )
        if options["workers"] == 1:
            y, errors = evaluate_project(x, output_names, evaluator, directory)
        else:
            with ProcessPoolExecutor(
                max_workers=options["workers"],
                mp_context=multiprocessing.get_context("spawn"),
                initializer=_initialize,
                initargs=(evaluator,),
            ) as pool:
                y, errors = evaluate_project(
                    x, output_names, _evaluate, directory, executor=pool
                )
        indices = pd.DataFrame()
        figures = {}
        if not errors:
            indices = analyze_outputs(names, x, y, output_names, options)
            figures = _render(indices, work)
        report = {
            "status": "incomplete_features" if errors else "screening_complete",
            "points": len(x),
            "parameters": len(names),
            "invalid_points": errors,
            "freeze_performed": False,
        }
        files = {
            f"inputs/{name}": prepared / name
            for name in verify_snapshot(prepared)["files"]
        }
        files |= {
            "prepared.json": prepared / "snapshot.json",
            **{
                f"points/{p.name}": p
                for p in sorted((directory / "points").glob("*.json"))
            },
            **figures,
        }
        path = create_snapshot(
            directory,
            "report",
            {"report": report, **metadata},
            {
                **tables,
                "evaluations.parquet": pd.DataFrame(y, columns=output_names),
                "indices.parquet": indices,
            },
            files,
        )
        logger.info("Raport Sobola: %s (%s)", path, report["status"])
        return path


def main(argv=None):
    """Uruchamia interfejs CLI: Warunkowy Sobol na parametrach wybranych z kompletnego Morrisa.

    Args:
        argv: Argumenty CLI; None odczytuje argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path)
    parser.add_argument("--fit", type=Path)
    parser.add_argument("--morris", type=Path)
    parser.add_argument("--output", required=True, type=Path)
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
    if args.snapshot is None or args.fit is None or args.morris is None:
        parser.error("wymagane --snapshot, --fit i --morris")
    screen(
        args.snapshot,
        args.fit,
        args.morris,
        args.output,
        args.config,
        resume=args.resume,
    )


if __name__ == "__main__":
    main()
