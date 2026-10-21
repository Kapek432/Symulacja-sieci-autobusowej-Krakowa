import pytest

from krakbus.calib.snapshot import verify_snapshot
from krakbus.validation.scaleout_run import (
    freeze_worker,
    pending_batches,
    training_frame,
)
from krakbus.validation.scaleout_snapshot import prepare_scaleout_snapshot


def test_batch_order_keeps_corridor_before_loo_and_ranking():
    batches = pending_batches(
        ["179", "124", "608"], ["123", "704"], ["124", "101", "123", "999"], {"179"}
    )
    assert batches == [["124", "608"], ["123", "704"], ["101"], ["999"]]


def test_training_ranking_reads_calib_support_without_legacy_audit(workspace, tmp_path):
    snapshot = prepare_scaleout_snapshot(workspace[0], tmp_path / "expanded")
    frame = training_frame(snapshot)
    assert set(frame.service_date) == {"2026-10-13"}
    assert set(frame.partition) == {"calib"}
    assert set(frame.route_id) == {"A", "B"}


def test_worker_resume_uses_archived_code_and_refuses_corruption(tmp_path):
    root = tmp_path / "root"
    (root / "src/pkg").mkdir(parents=True)
    (root / "configs").mkdir()
    (root / "data").mkdir()
    (root / "src/pkg/a.py").write_text("original")
    (root / "configs/config.yaml").write_text("budget: 64")
    worker = freeze_worker(root, tmp_path / "worker")
    (root / "src/pkg/a.py").write_text("new unrelated work")
    assert freeze_worker(root, worker) == worker
    assert (worker / "src/pkg/a.py").read_text() == "original"
    verify_snapshot(worker)
    (worker / "src/pkg/a.py").write_text("corrupt")
    with pytest.raises(ValueError, match="SHA"):
        freeze_worker(root, worker)
