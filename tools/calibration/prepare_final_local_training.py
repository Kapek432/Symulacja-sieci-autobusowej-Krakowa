"""Przywraca pełny bank CALIB wyłącznie w osobnej kopii do fitów lokalnych."""

import argparse
from pathlib import Path

import pandas as pd

from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.config import ROOT
from krakbus.logger import setup_logging


def prepare(root):
    """Sprawdza, że jedyną zmianą danych jest powrót chronionych końców CALIB."""
    spatial = root / "training"
    full = root / "observations/calib/final-training-source-v1"
    previous = verify_snapshot(spatial)
    original = verify_snapshot(full)
    if (
        previous["metadata"]["split"] != original["metadata"]["split"]
        or original["metadata"]["split"]["valid"]
        or {k: v for k, v in previous["files"].items() if k != "boundary.parquet"}
        != {k: v for k, v in original["files"].items() if k != "boundary.parquet"}
    ):
        raise ValueError("różne wejścia poza bankiem CALIB")
    ends = pd.read_parquet(full / "boundary.parquet")
    plan = pd.read_parquet(
        full / "plan.parquet", columns=["service_date", "trip_id", "route_id"]
    )
    labeled = ends.merge(
        plan.drop_duplicates(), on=["service_date", "trip_id"], validate="many_to_one"
    )
    protected = previous["metadata"]["spatial_holdout_routes"]
    selected = labeled.route_id.astype(str).isin(protected)
    reduced = labeled.loc[~selected].drop(columns="route_id").reset_index(drop=True)
    expected = pd.read_parquet(spatial / "boundary.parquet").reset_index(drop=True)
    try:
        pd.testing.assert_frame_equal(reduced, expected)
    except AssertionError as exc:
        raise ValueError(
            "zmiana banku nie jest tylko przywróceniem chronionych końców"
        ) from exc
    count = int(selected.sum())
    if count != previous["metadata"]["protected_boundary_rows_removed"]:
        raise ValueError("inna liczba chronionych końców CALIB")
    if not set(ends.service_date).issubset(original["metadata"]["split"]["calib"]):
        raise ValueError("bank zawiera dane spoza CALIB")
    return create_snapshot(
        root,
        "local-training",
        {
            **original["metadata"],
            "parent_training_identity": calibration_identity(previous),
            "spatial_training_sha256": sha256(spatial / "snapshot.json"),
            "full_bank_source_sha256": sha256(full / "snapshot.json"),
            "restored_boundary_rows": count,
            "purpose": "local_fits_only_after_spatial_forecasts_are_frozen",
        },
        {},
        {
            **{name: full / name for name in original["files"]},
            "local-preparation.py": Path(__file__).resolve(),
        },
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT / "data/processed/final-v1")
    args = parser.parse_args()
    setup_logging()
    prepare(args.root.resolve())


if __name__ == "__main__":
    main()
