import pandas as pd

from krakbus.calib.snapshot import sha256
from krakbus.validation.cli import execute
from krakbus.validation.rescore import rescore


def test_rescore_reuses_predictions_and_keeps_parent_identity(workspace, tmp_path):
    snapshot, registry, config = workspace
    source = tmp_path / "source"
    execute(snapshot, registry, source, config, resume=False, stage="compare")
    target = rescore(source, tmp_path / "rescored", snapshot, registry)
    assert sha256(source / "partitions/predict/events.parquet") == sha256(
        target / "partitions/predict/events.parquet"
    )
    assert not pd.read_parquet(target / "partitions/compare/metrics.parquet").empty


def test_rescore_archives_networks_missing_from_legacy_audit(workspace, tmp_path):
    import shutil

    from krakbus.calib.snapshot import create_snapshot, verify_snapshot

    snapshot, registry, config = workspace
    source = tmp_path / "source"
    execute(snapshot, registry, source, config, resume=False, stage="compare")
    audit = source / "partitions/audit"
    old = verify_snapshot(audit)
    backup = tmp_path / "backup"
    shutil.copytree(audit, backup)
    shutil.rmtree(audit)
    create_snapshot(
        audit.parent,
        "audit",
        old["metadata"],
        {},
        {
            name: backup / name
            for name in old["files"]
            if not name.startswith("network/") and name != "day-starts.parquet"
        },
    )
    target = rescore(source, tmp_path / "rescored", snapshot, registry)
    assert (target / "partitions/audit/day-starts.parquet").exists()
    assert (target / "partitions/audit/network/2026-10-14/trips.parquet").exists()
