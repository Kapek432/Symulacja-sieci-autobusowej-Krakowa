from krakbus.calib.context import CalibrationContext
from krakbus.calib.leave_line_out import calibration_identity
from krakbus.calib.snapshot import sha256, verify_snapshot
from krakbus.validation.scaleout_snapshot import prepare_scaleout_snapshot
from tests.validation.conftest import amended_snapshot


def test_expand_route_support_preserves_frozen_days_and_raw_inputs(workspace, tmp_path):
    source, _, _ = workspace
    narrow = amended_snapshot(
        source, tmp_path / "narrow", change_metadata=lambda m: m.update(routes=["A"])
    )
    original = verify_snapshot(narrow)
    output = prepare_scaleout_snapshot(narrow, tmp_path / "expanded")
    record = verify_snapshot(output)
    assert record["metadata"]["routes"] == ["A", "B"]
    assert record["metadata"]["split"] == original["metadata"]["split"]
    assert record["metadata"]["parent_training_identity"] == calibration_identity(
        original
    )
    assert sha256(narrow / "raw/events/2026-10-13.parquet") == sha256(
        output / "raw/events/2026-10-13.parquet"
    )
    api = CalibrationContext.load(output, ["B"])
    assert set(api.support.observed.service_date) == {"2026-10-13"}
    assert not api.support.segments.empty
