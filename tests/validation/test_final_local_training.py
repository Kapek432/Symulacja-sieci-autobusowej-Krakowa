"""Lokalna kopia przywraca tylko treningowe końce kursów chronionych linii."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from krakbus.calib.snapshot import create_snapshot, verify_snapshot


def test_local_training_restores_only_boundary_and_keeps_spatial_copy(tmp_path):
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/prepare_final_local_training.py"
    )
    spec = importlib.util.spec_from_file_location("local_training", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    plan = pd.DataFrame(
        {
            "service_date": ["2026-10-05"] * 2,
            "trip_id": ["a", "b"],
            "route_id": ["A", "B"],
        }
    )
    ends = pd.DataFrame(
        {
            "service_date": ["2026-10-05"] * 2,
            "trip_id": ["a", "b"],
            "arr_delay_s": [10.0, 20.0],
        }
    )
    base_meta = {"split": {"calib": ["2026-10-05"], "valid": []}}
    create_snapshot(
        tmp_path / "observations/calib",
        "final-training-source-v1",
        base_meta,
        {"plan.parquet": plan, "boundary.parquet": ends},
        {},
    )
    training = create_snapshot(
        tmp_path,
        "training",
        {
            **base_meta,
            "spatial_holdout_routes": ["B"],
            "protected_boundary_rows_removed": 1,
        },
        {"plan.parquet": plan, "boundary.parquet": ends.iloc[:1]},
        {},
    )
    target = module.prepare(tmp_path)
    pd.testing.assert_frame_equal(pd.read_parquet(target / "boundary.parquet"), ends)
    assert len(pd.read_parquet(training / "boundary.parquet")) == 1
    meta = verify_snapshot(target)["metadata"]
    assert meta["restored_boundary_rows"] == 1
    assert meta["parent_training_identity"]["days"] == ["2026-10-05"]
    module.prepare(tmp_path)
    wrong_root = tmp_path / "wrong"
    wrong_ends = ends.copy()
    wrong_ends.loc[0, "arr_delay_s"] = 999
    create_snapshot(
        wrong_root / "observations/calib",
        "final-training-source-v1",
        base_meta,
        {"plan.parquet": plan, "boundary.parquet": wrong_ends},
        {},
    )
    create_snapshot(
        wrong_root,
        "training",
        {
            **base_meta,
            "spatial_holdout_routes": ["B"],
            "protected_boundary_rows_removed": 1,
        },
        {"plan.parquet": plan, "boundary.parquet": ends.iloc[:1]},
        {},
    )
    with pytest.raises(ValueError, match="nie jest tylko przywróceniem"):
        module.prepare(wrong_root)
