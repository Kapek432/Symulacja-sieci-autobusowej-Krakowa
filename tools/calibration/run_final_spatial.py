"""Zamraża prognozy chronionych linii bez odczytu przyszłych obserwacji GPS."""

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import yaml

from krakbus.calib.context import CalibrationContext
from krakbus.calib.empirical_boundary import EmpiricalBoundary, audit_training_boundary
from krakbus.calib.freeze import freeze_predictions, verify_model_commit
from krakbus.calib.leave_line_out import calibration_identity, predict
from krakbus.calib.registry import ModelRegistry, require_loo_freeze
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.ingest.gtfs_versions import load_schedule
from krakbus.logger import setup_logging
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network

REPO = Path(__file__).resolve().parents[2]
logger = logging.getLogger(__name__)


def check_models(registry):
    """Odrzuca zmianę warstw podczas przygotowywania prognoz."""
    if any(
        sha256(registry.root / name) != value for name, value in registry.hashes.items()
    ):
        raise ValueError("zmienione warstwy modeli")


def predict_day(net, registry, bank, seeds, root, split, provenance):
    """Zapisuje lub weryfikuje pełny dzień prognoz z treningowego banku."""
    check_models(registry)
    bank_hash = hashlib.sha256(
        pd.util.hash_pandas_object(bank.table, index=False).values.tobytes()
    ).hexdigest()
    provenance = {**provenance, "bank_sha256": bank_hash}
    day_split = {"calib": split["calib"], "valid": [net.service_date]}
    expected = {
        "routes": list(registry.excluded_routes),
        "model_hashes": registry.hashes,
        "split": day_split,
        "seeds": seeds,
        "provenance": provenance,
    }
    target = root / net.service_date
    if target.exists():
        meta = verify_snapshot(target)["metadata"]
        if any(meta.get(k) != v for k, v in expected.items()):
            raise ValueError("inna prognoza dnia; wymagana nowa wersja")
        return target
    path = predict(
        {net.service_date: net},
        registry,
        list(registry.excluded_routes),
        bank,
        seeds,
        target,
        day_split,
        provenance,
    )
    check_models(registry)
    return path


def assemble(parts, registry, split, seeds, output, provenance):
    """Łączy dni strumieniowo w standardowy artefakt prognoz leave-line-out."""
    check_models(registry)
    records = {}
    for path in parts:
        record = verify_snapshot(path)
        meta = record["metadata"]
        days = meta["split"]["valid"]
        if (
            len(days) != 1
            or days[0] in records
            or meta["split"]["calib"] != split["calib"]
            or meta["model_hashes"] != registry.hashes
            or meta["seeds"] != seeds
            or meta["routes"] != list(registry.excluded_routes)
            or any(meta["provenance"].get(k) != v for k, v in provenance.items())
        ):
            raise ValueError("niezgodne części prognozy przestrzennej")
        records[days[0]] = (path, record)
    if set(records) != set(split["valid"]):
        raise ValueError("niepełny zbiór dni prognozy")
    common = next(iter(records.values()))[1]["metadata"]
    if any(
        r["metadata"]["provenance"] != common["provenance"] for _, r in records.values()
    ):
        raise ValueError("różne banki lub źródła dni prognozy")
    metadata = {
        **common,
        "split": split,
        "parts": {
            d: sha256(p / "snapshot.json") for d, (p, _) in sorted(records.items())
        },
    }
    if output.exists():
        previous = verify_snapshot(output)
        if previous["metadata"] != metadata:
            raise ValueError("inna złożona prognoza; wymagana nowa wersja")
        return output
    with tempfile.TemporaryDirectory() as temporary:
        combined = Path(temporary) / "events.parquet"
        first = records[min(records)][0]
        schema = pq.ParquetFile(first / "events.parquet").schema_arrow
        with pq.ParquetWriter(combined, schema, compression="zstd") as writer:
            for path, _ in [records[d] for d in sorted(records)]:
                for batch in pq.ParquetFile(path / "events.parquet").iter_batches(
                    batch_size=65536
                ):
                    writer.write_table(pa.Table.from_batches([batch]).cast(schema))
        coverage = pd.concat(
            [pd.read_parquet(p / "coverage.parquet") for p, _ in records.values()],
            ignore_index=True,
        )
        sources = {
            "events.parquet": combined,
            "bank.parquet": first / "bank.parquet",
            "global.yaml": registry.root / "global.yaml",
            "groups.yaml": registry.root / "groups.yaml",
        }
        for day, (path, _) in records.items():
            sources[f"plan/{day}.parquet"] = path / f"plan/{day}.parquet"
            sources[f"parts/{day}.json"] = path / "snapshot.json"
        check_models(registry)
        return create_snapshot(
            output.parent,
            output.name,
            metadata,
            {"coverage.parquet": coverage},
            sources,
        )


def generate(root, registry_path, policy_path):
    """Generuje przyszłe sieci wyłącznie z GTFS, a bank wyłącznie z CALIB."""
    registry_record = verify_snapshot(registry_path)
    registry = ModelRegistry.load(registry_path)
    training = root / "training"
    record = verify_snapshot(training)
    if registry_record["metadata"]["training_sha256"] != sha256(
        training / "snapshot.json"
    ):
        raise ValueError("inna migawka treningowa warstw")
    roles = yaml.safe_load((registry_path / "global.yaml").read_text())["calibration"]
    if roles["calibration_identity"] != calibration_identity(record):
        raise ValueError("inna tożsamość kalibracji warstw")
    worker = (root / "worker").resolve()
    verify_snapshot(worker)
    if registry_record["metadata"]["worker_sha256"] != sha256(worker / "snapshot.json"):
        raise ValueError("inny kod symulacji")
    cohort = verify_snapshot(root / "cohort-inputs")
    if record["metadata"]["cohort_snapshot_sha256"] != sha256(
        root / "cohort-inputs/snapshot.json"
    ):
        raise ValueError("inny podział kohort treningu")
    policy = yaml.safe_load(policy_path.read_text())
    seeds = policy["seeds"]
    if len(seeds) < 30 or len(set(seeds)) != len(seeds):
        raise ValueError("wymagane co najmniej 30 różnych seedów")
    calibration = yaml.safe_load((training / "config.yaml").read_text())["calibration"]
    used = set(calibration["fit"]["seeds"])
    for stage in ["groups", "stability", "interaction_fit"]:
        used.update(calibration[stage]["evaluation_seeds"])
    if used & set(seeds):
        raise ValueError("seedy prognoz muszą być rozłączne z oceną celu treningowego")
    cohorts = cohort["metadata"]["cohorts"]
    if not set(policy["future_cohorts"]).issubset(
        {"selection", "special_selection", "test", "special_test"}
    ):
        raise ValueError("prognozy dotyczą wyłącznie przyszłych kohort")
    dates = sorted(d for name in policy["future_cohorts"] for d in cohorts[name])
    split = {"calib": record["metadata"]["split"]["calib"], "valid": dates}
    if len(dates) != len(set(dates)) or set(dates) & set(split["calib"]):
        raise ValueError("powtórzone lub treningowe daty prognoz")
    verify_snapshot(root / "raw-inputs")
    static = root / "raw-inputs/static"
    feed_hashes = {p.name: sha256(p) for p in sorted(static.glob("*.zip"))}
    provenance = {
        "training_snapshot_sha256": sha256(training / "snapshot.json"),
        "worker_sha256": sha256(worker / "snapshot.json"),
        "cohort_sha256": sha256(root / "cohort-inputs/snapshot.json"),
        "gtfs_sha256": feed_hashes,
        "policy_sha256": sha256(policy_path),
        "producer_sha256": sha256(Path(__file__).resolve()),
    }
    context = CalibrationContext.load(training, list(registry.training_routes))
    audit = audit_training_boundary(
        context, registry.training_routes, registry.excluded_routes
    )
    bank = EmpiricalBoundary.from_context(
        context,
        registry.training_routes,
        registry.excluded_routes,
        registry.assignments,
    )
    if not set(bank.table.service_date).issubset(split["calib"]):
        raise ValueError("bank zawiera dzień spoza CALIB")
    # Przyszłe sieci budujemy po jednej; bank nie potrzebuje już 19 sieci treningu.
    del context
    index = index_schedule(load_schedule(static))
    zone = record["metadata"]["config"]["data"]["timezone"]
    parts = []
    for i, day in enumerate(dates):
        (root / "spatial-progress.json").write_text(
            json.dumps(
                {
                    "stage": "spatial_predictions",
                    "status": "running",
                    "day": day,
                    "completed_days": i,
                    "n_days": len(dates),
                    "seeds_per_day": len(seeds),
                },
                indent=2,
            )
            + "\n"
        )
        logger.info("Prognozy przestrzenne: dzień %s (%d/%d)", day, i + 1, len(dates))
        net = build_network(index, day, zone)
        parts.append(
            predict_day(
                net, registry, bank, seeds, root / "spatial-parts", split, provenance
            )
        )
    prediction = assemble(
        parts, registry, split, seeds, root / "spatial-predictions", provenance
    )
    pred = verify_snapshot(prediction)
    metadata = {
        "routes": list(registry.excluded_routes),
        "model_hashes": registry.hashes,
        "split": split,
        "prediction_sha256": sha256(prediction / "snapshot.json"),
        "scored": False,
        "future_observations_used": False,
        "provenance": provenance,
    }
    sources = {f"predictions/{name}": prediction / name for name in pred["files"]}
    sources.update(
        {
            "predictions/snapshot.json": prediction / "snapshot.json",
            "policy.yaml": policy_path,
            "producer.py": Path(__file__).resolve(),
        }
    )
    artifact = create_snapshot(
        root, "spatial-loo", metadata, {"boundary-audit.parquet": audit}, sources
    )
    (root / "spatial-progress.json").write_text(
        json.dumps(
            {
                "stage": "spatial_predictions",
                "status": "complete",
                "n_days": len(dates),
                "artifact_sha256": sha256(artifact / "snapshot.json"),
            },
            indent=2,
        )
        + "\n"
    )
    return artifact


def seal(registry_path, artifact, model_commit):
    """Wiąże rzeczywisty commit modeli z gotowymi prognozami przed fitami lokalnymi."""
    registry = ModelRegistry.load(registry_path)
    verify_model_commit(registry, model_commit)
    flag = registry_path / "loo_freeze.yaml"
    if flag.exists():
        require_loo_freeze(registry, registry.excluded_routes)
        old = yaml.safe_load(flag.read_text())
        if old["model_commit"] != model_commit or old["artifact_sha256"] != sha256(
            artifact / "snapshot.json"
        ):
            raise ValueError("inne istniejące zamrożenie przestrzenne")
        return
    freeze_predictions(registry_path, artifact, model_commit)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=REPO / "data/processed/final-v1")
    parser.add_argument(
        "--registry", type=Path, default=REPO / "configs/final/v1/spatial"
    )
    parser.add_argument(
        "--policy", type=Path, default=REPO / "configs/final/v1/spatial-evaluation.yaml"
    )
    parser.add_argument("--phase", choices=["predict", "seal", "all"], default="all")
    parser.add_argument("--model-commit")
    parser.add_argument("--execute", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    setup_logging()
    root, registry, policy = (
        args.root.resolve(),
        args.registry.resolve(),
        args.policy.resolve(),
    )
    if args.execute:
        generate(root, registry, policy)
        return
    if args.phase in ["seal", "all"] and not args.model_commit:
        parser.error("zamrożenie wymaga rzeczywistego --model-commit")
    try:
        if args.phase in ["predict", "all"]:
            worker = (root / "worker").resolve()
            verify_snapshot(worker)
            subprocess.run(
                [
                    sys.executable,
                    str(Path(__file__).resolve()),
                    "--root",
                    str(root),
                    "--registry",
                    str(registry),
                    "--policy",
                    str(policy),
                    "--execute",
                ],
                cwd=worker,
                env={
                    **os.environ,
                    "PYTHONPATH": str(worker / "src"),
                    "OPENBLAS_NUM_THREADS": "1",
                    "OMP_NUM_THREADS": "1",
                },
                check=True,
            )
        if args.phase in ["seal", "all"]:
            seal(registry, root / "spatial-loo", args.model_commit)
            (root / "spatial-progress.json").write_text(
                json.dumps(
                    {
                        "stage": "spatial_freeze",
                        "status": "complete",
                        "artifact_sha256": sha256(root / "spatial-loo/snapshot.json"),
                        "model_commit": args.model_commit,
                    },
                    indent=2,
                )
                + "\n"
            )
    except BaseException as exc:
        (root / "spatial-progress.json").write_text(
            json.dumps(
                {
                    "stage": "spatial_freeze",
                    "status": "failed",
                    "error": str(exc),
                },
                indent=2,
            )
            + "\n"
        )
        raise


if __name__ == "__main__":
    main()
