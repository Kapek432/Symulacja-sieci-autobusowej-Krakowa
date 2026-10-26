"""validate-model: ocena modeli przy zamrożonym protokole i wejściach."""

import argparse
import logging
from dataclasses import asdict, replace
from importlib.metadata import version
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.config import DEFAULT_CONFIG, ROOT
from krakbus.logger import setup_logging
from krakbus.validation.artifacts import completed_partition, open_run, write_partition
from krakbus.validation.baselines import fit_baselines, predict_baseline
from krakbus.validation.inputs import load_inputs
from krakbus.validation.metrics import score
from krakbus.validation.predict import predict_des
from krakbus.validation.protocol import load_protocol
from krakbus.validation.uncertainty import summarize_days

logger = logging.getLogger(__name__)


def execute(
    snapshot: Path,
    registry: Path,
    output: Path,
    config: Path,
    *,
    resume: bool,
    stage: str,
) -> Path:
    """Wykonuje wybrany etap wznawialnej walidacji na zamrożonych wejściach.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.
        registry: Katalog rejestru zamrożonych modeli.
        output: Docelowy katalog artefaktu lub plik wynikowy.
        config: Ścieżka konfiguracji YAML zawierającej protokół walidacji.
        resume: Czy wznowić istniejące uruchomienie po sprawdzeniu tożsamości wejść.
        stage: Etap walidacji do wykonania zgodnie z interfejsem polecenia.

    Returns:
        Katalog uruchomienia lub końcowego raportu zależnie od etapu.
    """
    if stage == "report":
        from krakbus.validation.report import render_report

        return render_report(output, output / "reports/final")
    if stage not in ("audit", "predict", "compare", "blocks", "all"):
        raise ValueError(f"etap jeszcze niedostępny: {stage}")
    protocol = load_protocol(config)
    inputs = load_inputs(snapshot, registry, protocol)
    identity = {
        "protocol": asdict(protocol),
        "inputs": inputs.fingerprints,
        "config_sha256": sha256(config),
        "code": {
            str(p.relative_to(ROOT)): sha256(p)
            for p in sorted((ROOT / "src").rglob("*.py"))
        },
        "versions": {
            name: version(name)
            for name in ("numpy", "pandas", "pyarrow", "scipy", "simpy")
        },
    }
    open_run(output, identity, resume=resume)
    if not completed_partition(output, "audit"):
        sources = {
            "config.yaml": config,
            "inputs/training-snapshot.json": snapshot / "snapshot.json",
        }
        sources.update(
            {"models/" + name: registry / name for name in inputs.fingerprints["model"]}
        )
        sources.update({"code/" + name: ROOT / name for name in identity["code"]})
        expected = {"config.yaml": identity["config_sha256"]}
        expected.update(
            {
                "models/" + name: value
                for name, value in inputs.fingerprints["model"].items()
            }
        )
        expected.update(
            {"code/" + name: value for name, value in identity["code"].items()}
        )
        networks = {
            f"network/{day}/{name}.parquet": frame
            for day, net in inputs.networks.items()
            for name, frame in {
                "trips": net.trips.reset_index(),
                "stop_times": net.stop_times,
                "segments": net.segments.reset_index(),
            }.items()
        }
        write_partition(
            output,
            "audit",
            {
                "coverage.parquet": inputs.statuses,
                "plan.parquet": inputs.plan,
                "observed.parquet": inputs.observed,
                "training.parquet": inputs.training,
                "bank.parquet": inputs.boundary.table,
                "stops.parquet": inputs.stops,
                "day-starts.parquet": pd.DataFrame(
                    [
                        {"service_date": day, "day_start": net.day_start}
                        for day, net in inputs.networks.items()
                    ]
                ),
                **networks,
                "cohorts.parquet": pd.DataFrame(
                    [
                        {
                            "cohort": name,
                            "n_days": len(days),
                            "status": "available" if days else "unavailable",
                        }
                        for name, days in protocol.cohorts
                    ]
                ),
            },
            sources=sources,
            expected_sources=expected,
        )
    logger.info(
        "Audit OK: %d poprawnych przyjazdów walidacyjnych, %s",
        int(inputs.observed.arr_delay_s.notna().sum()),
        output,
    )
    if stage == "audit":
        return output
    if stage == "blocks":
        from krakbus.validation.city import run_city

        run_city(inputs, protocol, output)
        return output
    if not completed_partition(output, "predict"):
        baseline_names = set(protocol.variants) & {"schedule", "ar", "empirical"}
        fitted = None
        if baseline_names:
            fitted = fit_baselines(
                inputs.training, inputs.registry.assignments, protocol
            )
            if not completed_partition(output, "baseline-fit"):
                write_partition(
                    output,
                    "baseline-fit",
                    {
                        name + ".parquet": fitted[name]
                        for name in ("ar", "increments", "starts")
                    },
                )
        predictions = pd.concat(
            [
                predict_baseline(fitted, variant, inputs, protocol)
                if variant in baseline_names
                else predict_des(inputs, protocol, variant=variant)
                for variant in protocol.variants
            ],
            ignore_index=True,
        )
        if predictions.empty:
            predictions = pd.DataFrame(
                columns=[
                    "service_date",
                    "trip_id",
                    "stop_sequence",
                    "route_id",
                    "arr_delay_s",
                    "dep_delay_s",
                    "replication",
                    "variant",
                    "cohort",
                    "model_mode",
                ]
            )
        write_partition(output, "predict", {"events.parquet": predictions})
    if stage == "predict":
        return output
    if not completed_partition(output, "compare"):
        predictions = pd.read_parquet(output / "partitions/predict/events.parquet")
        main_variants = tuple(v for v in protocol.variants if v != "m3_known_day")
        if not main_variants:
            raise ValueError(
                "diagnostyka warunkowa wymaga bezwarunkowego modelu porównawczego"
            )
        tables = score(
            inputs.plan,
            inputs.observed,
            predictions.loc[predictions.variant.isin(main_variants)],
            replace(protocol, variants=main_variants),
        )
        tables["summary"] = summarize_days(tables["metrics"], protocol)
        write_partition(
            output,
            "compare",
            {name + ".parquet": frame for name, frame in tables.items()},
        )
    if "m3_known_day" in protocol.variants and not completed_partition(
        output, "conditional"
    ):
        predictions = pd.read_parquet(output / "partitions/predict/events.parquet")
        conditional = predictions.loc[predictions.variant.eq("m3_known_day")]
        diagnostic_protocol = replace(protocol, variants=("m3_known_day",))
        tables = score(inputs.plan, inputs.observed, conditional, diagnostic_protocol)
        tables["summary"] = summarize_days(tables["metrics"], diagnostic_protocol)
        write_partition(
            output,
            "conditional",
            {
                name + ".parquet": table.assign(conditional=True)
                for name, table in tables.items()
            },
        )
    logger.info("Porównanie ukończone: %s", output)
    if stage == "all":
        from krakbus.validation.report import render_report

        render_report(output, output / "reports/final")
    return output


def main(argv=None):
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki.

    Args:
        argv: Argumenty wiersza poleceń; None pobiera argumenty procesu.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "registry", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument(
        "--stage",
        choices=("audit", "predict", "compare", "blocks", "report", "all"),
        default="all",
    )
    args = parser.parse_args(argv)
    setup_logging()
    execute(
        args.snapshot,
        args.registry,
        args.output,
        args.config,
        resume=args.resume,
        stage=args.stage,
    )


if __name__ == "__main__":
    main()
