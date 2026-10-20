import pandas as pd
import pytest

from krakbus.validation.artifacts import (
    completed_partition,
    open_run,
    write_partition,
)


def test_resume_refuses_changed_route_yaml(tmp_path):
    output = tmp_path / "run"
    open_run(output, {"model": {"routes/A.yaml": "first"}}, resume=False)
    with pytest.raises(ValueError, match="tożsamość"):
        open_run(output, {"model": {"routes/A.yaml": "changed"}}, resume=True)


def test_partial_write_not_complete(tmp_path):
    open_run(tmp_path / "run", {}, resume=False)
    partial = tmp_path / "run/partitions/first"
    partial.mkdir(parents=True)
    pd.DataFrame({"a": [1]}).to_parquet(partial / "events.parquet")
    assert not completed_partition(tmp_path / "run", "first")


def test_resume_rebuilds_partial_without_losing_diagnostics(tmp_path):
    output = tmp_path / "run"
    open_run(output, {}, resume=False)
    partial = output / "partitions/first"
    partial.mkdir(parents=True)
    (partial / "error.log").write_text("interrupted")
    write_partition(output, "first", {"events.parquet": pd.DataFrame({"a": [1]})})
    assert completed_partition(output, "first")
    logs = list((output / "partitions").glob(".incomplete-first-*/error.log"))
    assert len(logs) == 1
    assert logs[0].read_text() == "interrupted"


def test_resume_verifies_partition_sha(tmp_path):
    output = tmp_path / "run"
    open_run(output, {}, resume=False)
    partition = write_partition(
        output, "first", {"events.parquet": pd.DataFrame({"a": [1]})}
    )
    assert completed_partition(output, "first")
    assert open_run(output, {}, resume=True)["identity"] == {}
    (partition / "events.parquet").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA"):
        completed_partition(output, "first")
    with pytest.raises(ValueError, match="SHA"):
        open_run(output, {}, resume=True)


def test_existing_run_requires_resume(tmp_path):
    output = tmp_path / "run"
    open_run(output, {}, resume=False)
    with pytest.raises(ValueError, match="resume"):
        open_run(output, {}, resume=False)


def test_partition_is_immutable_and_rejects_traversal(tmp_path):
    output = tmp_path / "run"
    open_run(output, {}, resume=False)
    path = write_partition(
        output, "first", {"events.parquet": pd.DataFrame({"a": [1]})}
    )
    with pytest.raises(ValueError):
        write_partition(
            output, "../outside", {"events.parquet": pd.DataFrame({"a": [2]})}
        )
    with pytest.raises(ValueError):
        write_partition(output, "first", {"events.parquet": pd.DataFrame({"a": [2]})})
    assert pd.read_parquet(path / "events.parquet").a.tolist() == [1]
