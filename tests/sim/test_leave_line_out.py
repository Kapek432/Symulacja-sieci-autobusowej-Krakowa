import pandas as pd
import pytest

from krakbus.calib.empirical_boundary import EmpiricalBoundary
from krakbus.calib.leave_line_out import check_schedule, plan_frame, predict
from krakbus.calib.snapshot import verify_snapshot

from .test_calibration_api import context
from .test_registry import registry


def test_predictions_are_frozen_before_any_holdout_outcomes(small_net, tmp_path):
    reg = registry(tmp_path)
    ctx, _, _ = context(small_net)
    ctx.end_delays = {
        small_net.service_date: pd.Series({"A0": 10.0, "A1": 20.0, "A2": 30.0})
    }
    bank = EmpiricalBoundary.from_context(ctx, ["A"], ["X"], {})
    # Synthetic line IDs for real engine, all locals from pooled, no observed holdout inputs.
    path = predict(
        {small_net.service_date: small_net},
        reg,
        ["A", "B"],
        bank,
        [1, 2],
        tmp_path / "pred",
        {"calib": [small_net.service_date], "valid": []},
        {},
    )
    meta = verify_snapshot(path)["metadata"]
    assert meta["boundary"] == "empirical_training_only"
    assert meta["model_hashes"] == reg.hashes
    events = pd.read_parquet(path / "events.parquet")
    assert set(events.replication) == {1, 2}
    assert not (path / "observed.parquet").exists()


def test_gtfs_drift_is_rejected_before_scoring(small_net):
    plan = plan_frame(small_net)
    raw = plan.assign(arr_good=True, dep_good=True)
    check_schedule(raw, plan)
    raw.loc[0, "arr_s"] += 60
    with pytest.raises(ValueError, match="GTFS"):
        check_schedule(raw, plan)


def test_future_validation_days_do_not_change_frozen_calibration_identity():
    from krakbus.calib.leave_line_out import calibration_identity

    original = {
        "metadata": {"split": {"calib": ["2026-10-05"], "valid": ["2026-10-06"]}},
        "files": {
            "raw/events/2026-10-05.parquet": "train",
            "raw/events/2026-10-06.parquet": "old-valid",
            "boundary.parquet": "ends",
        },
    }
    extended = {
        "metadata": {
            "split": {"calib": ["2026-10-05"], "valid": ["2026-10-06", "2026-10-15"]}
        },
        "files": {**original["files"], "raw/events/2026-10-15.parquet": "new-valid"},
    }
    assert calibration_identity(original) == calibration_identity(extended)
    extended["files"]["raw/events/2026-10-05.parquet"] = "changed"
    assert calibration_identity(original) != calibration_identity(extended)
