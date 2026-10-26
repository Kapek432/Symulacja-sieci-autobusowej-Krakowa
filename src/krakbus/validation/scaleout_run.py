"""Wznawialna kolejka kalibracji; procesy używają zarchiwizowanego kodu."""

import argparse
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd

from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.summary import KEY
from krakbus.config import ROOT
from krakbus.logger import setup_logging
from krakbus.validation.artifacts import open_run
from krakbus.validation.scaleout import build_registry, coverage, rank_routes

logger = logging.getLogger(__name__)


def pending_batches(corridor, excluded, ranking, accepted):
    """Układa rozłączne partie kalibracji: korytarz, wykluczone linie, ranking.

    Args:
        corridor: Linie korytarza kalibrowane w pierwszej kolejności.
        excluded: Wykluczone linie wymagające osobnej partii kalibracji.
        ranking: Identyfikatory linii w kolejności malejącej liczby zdarzeń calib.
        accepted: Identyfikatory linii z już zaakceptowanym modelem indywidualnym.

    Returns:
        Lista niepustych list linii; zaakceptowane i wcześniej przydzielone linie są
        pomijane.
    """
    seen = set(accepted)
    batches = []
    for routes in [corridor, excluded, *[[r] for r in ranking]]:
        batch = [r for r in routes if r not in seen]
        seen.update(batch)
        if batch:
            batches.append(batch)
    return batches


def freeze_worker(root: Path, output: Path) -> Path:
    """Archiwizuje źródła i konfigurację procesu kalibracyjnego.

    Args:
        root: Katalog główny źródeł lub plików wynikowych.
        output: Docelowy katalog artefaktu lub plik wynikowy.

    Returns:
        Katalog zweryfikowanej migawki kodu z dowiązaniem do danych projektu.
    """
    if output.exists():
        verify_snapshot(output)
        return output
    sources = {
        str(p.relative_to(root)): p
        for folder, glob in (("src", "*.py"), ("configs", "*.yaml"))
        for p in (root / folder).rglob(glob)
    }
    result = create_snapshot(
        output.parent, output.name, {"kind": "calibration-worker"}, {}, sources
    )
    (result / "data").symlink_to((root / "data").resolve(), target_is_directory=True)
    return result


def training_frame(snapshot: Path):
    """Odtwarza ramkę rankingową wyłącznie z dni calib migawki.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.

    Returns:
        Obserwacje połączone z linią według klucza zdarzenia, z `partition=calib`.
    """
    metadata = verify_snapshot(snapshot)["metadata"]
    frame = pd.read_parquet(snapshot / "observed.parquet")
    if not frame.service_date.isin(metadata["split"]["calib"]).all():
        raise ValueError("ranking zawiera dzień spoza calib")
    plan = pd.read_parquet(snapshot / "plan.parquet")
    return frame.merge(plan[KEY + ["route_id"]], on=KEY, validate="one_to_one").assign(
        partition="calib"
    )


def run(snapshot: Path, output: Path, *, resume=False):
    """Kalibruje kolejne partie linii do docelowego pokrycia zdarzeń calib.

    Args:
        snapshot: Katalog migawki wejść z manifestem `snapshot.json`.
        output: Docelowy katalog artefaktu lub plik wynikowy.
        resume: Czy wznowić istniejące uruchomienie po sprawdzeniu tożsamości wejść.

    Returns:
        Ścieżka ostatniego opublikowanego rejestru modeli.
    """
    training = training_frame(snapshot)
    worker = freeze_worker(ROOT, output / "worker")
    config = worker / "configs/config.yaml"
    import yaml

    raw = yaml.safe_load(config.read_text())
    target = raw["validation"]["coverage_target"]
    registry = worker / "configs/calib"
    source_record = verify_snapshot(snapshot)
    identity = {
        "snapshot_sha256": sha256(snapshot / "snapshot.json"),
        "worker_sha256": sha256(worker / "snapshot.json"),
        "target": target,
        "batch": raw["calibration"]["batch"],
    }
    # Keep the run manifest separate from the pre-existing archived worker.
    open_run(output / "execution", identity, resume=resume)
    ranking = rank_routes(training, target)
    ranking.to_csv(output / "ranking.csv", index=False)
    reusable = (
        ROOT / "data/processed/calib_batch/pilot179-v1/report/route-179/route.yaml"
    )
    published = output / "registries/initial"
    if published.exists():
        verify_snapshot(published)
    else:
        build_registry(registry, [reusable], published)
    initial = verify_snapshot(published)["metadata"]["accepted_routes"]
    corridor = list(map(str, raw["validation"]["routes"]))
    if "608" in source_record["metadata"]["routes"]:
        corridor.append("608")
    batches = pending_batches(
        corridor,
        list(map(str, raw["validation"]["excluded_routes"])),
        ranking.route_id.tolist(),
        initial,
    )
    outcomes = []
    for index, routes in enumerate(batches):
        current = coverage(training, published)
        # Always finish both prescribed initial batches before the coverage stop.
        if (
            index >= 2
            and current.loc[current.calibrated, "event_share"].sum() >= target
        ):
            break
        batch = output / f"batch-{index + 2:03d}"
        report = batch / "report"
        started = time.monotonic()
        if not report.exists():
            command = [
                sys.executable,
                "-m",
                "krakbus.calib.batch",
                "--snapshot",
                str(snapshot.resolve()),
                "--registry",
                str(registry.resolve()),
                "--routes",
                *routes,
                "--output",
                str(batch.resolve()),
                "--config",
                str(config.resolve()),
            ]
            if batch.exists():
                command.append("--resume")
            with (output / f"batch-{index + 2:03d}.log").open("a") as log:
                logger.info("Batch %s, linie %s", index + 2, routes)
                subprocess.run(
                    command,
                    cwd=worker,
                    env={**os.environ, "PYTHONPATH": str(worker / "src")},
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
        record = verify_snapshot(report)
        results = record["metadata"]["results"]
        outcomes.extend(
            {
                **r,
                "batch": index + 2,
                "invocation_elapsed_s": time.monotonic() - started,
            }
            for r in results
        )
        next_registry = output / f"registries/batch-{index + 2:03d}"
        if not next_registry.exists():
            build_registry(
                published,
                [
                    report / f"route-{r['route_id']}/route.yaml"
                    for r in results
                    if r["status"] == "ok"
                ],
                next_registry,
            )
        else:
            verify_snapshot(next_registry)
        published = next_registry
        current = coverage(training, published)
        current.to_csv(output / "coverage.csv", index=False)
        pd.DataFrame(outcomes).to_csv(output / "outcomes.csv", index=False)
        logger.info(
            "Coverage %.3f, rejestr %s",
            current.loc[current.calibrated, "event_share"].sum(),
            published,
        )
    final = coverage(training, published)
    summary = {
        "registry": str(published.resolve()),
        "coverage": float(final.loc[final.calibrated, "event_share"].sum()),
        "target": target,
        "accepted_routes": final.loc[final.calibrated, "route_id"].tolist(),
    }
    (output / "result.json").write_text(json.dumps(summary, indent=2))
    return published


def main():
    """Uruchamia interfejs wiersza poleceń modułu i zapisuje lub loguje wyniki."""
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("snapshot", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    setup_logging()
    run(
        args.snapshot.resolve(),
        args.output.resolve(),
        resume=args.resume,
    )


if __name__ == "__main__":
    main()
