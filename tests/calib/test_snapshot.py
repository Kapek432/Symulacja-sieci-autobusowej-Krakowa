import json

import pandas as pd
import pytest

from krakbus.calib.snapshot import create_snapshot, verify_snapshot


def test_snapshot_uses_own_copies_after_source_changes(tmp_path):
    raw = tmp_path / "events.parquet"
    pd.DataFrame({"value": [1.0]}).to_parquet(raw)
    tables = {"support.parquet": pd.DataFrame({"trip_id": ["a"]})}
    target = create_snapshot(
        tmp_path / "runs",
        "first",
        {"split_id": "s1"},
        tables,
        {"raw/events.parquet": raw},
    )
    raw.unlink()
    meta = verify_snapshot(target)
    assert meta["metadata"]["split_id"] == "s1"
    assert pd.read_parquet(target / "raw/events.parquet").value.tolist() == [1.0]
    (target / "support.parquet").write_bytes(b"corrupt")
    with pytest.raises(ValueError, match="SHA"):
        verify_snapshot(target)


def test_idempotence_and_changed_inputs_require_new_snapshot(tmp_path):
    raw = tmp_path / "raw"
    raw.write_bytes(b"one")
    args = (tmp_path / "runs", "first", {"split_id": "s1"}, {}, {"raw": raw})
    target = create_snapshot(*args)
    original = (target / "snapshot.json").read_bytes()
    assert create_snapshot(*args) == target
    assert (target / "snapshot.json").read_bytes() == original
    raw.write_bytes(b"two")
    with pytest.raises(ValueError, match="now"):
        create_snapshot(*args)
    with pytest.raises(ValueError):
        create_snapshot(tmp_path, "../escape", {}, {}, {})
    assert json.loads(original)["sources"]["raw"]


def test_missing_source_leaves_no_partial_experiment(tmp_path):
    with pytest.raises(FileNotFoundError):
        create_snapshot(tmp_path, "bad", {}, {}, {"raw": tmp_path / "missing"})
    assert not (tmp_path / "bad").exists()


def test_repeat_accepts_json_serialized_settings_and_rejects_escape(tmp_path):
    args = (tmp_path, "tuple", {"settings": {"quantiles": (0.1, 0.5)}}, {}, {})
    assert create_snapshot(*args) == create_snapshot(*args)
    with pytest.raises(ValueError, match="poza"):
        create_snapshot(
            tmp_path, "escape", {}, {"../outside": pd.DataFrame({"a": [1]})}, {}
        )


def test_copy_must_match_revision_used_to_prepare_tables(tmp_path):
    from krakbus.calib.snapshot import sha256

    raw = tmp_path / "raw"
    raw.write_bytes(b"initial revision")
    expected = {"raw": sha256(raw)}
    raw.write_bytes(b"pipeline changed it")
    with pytest.raises(ValueError, match="rewizj"):
        create_snapshot(
            tmp_path / "runs", "race", {}, {}, {"raw": raw}, expected_sources=expected
        )
    assert not (tmp_path / "runs/race").exists()
