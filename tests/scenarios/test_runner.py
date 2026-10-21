import json
from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.runner import read_events, run_experiment
from tests.scenarios.test_inputs import protocol


def test_determinism_resume_and_corruption(workspace, tmp_path):
    p = protocol(workspace)
    left, right = tmp_path / "left", tmp_path / "right"
    run_experiment(p, workspace[2], left, resume=False)
    run_experiment(p, workspace[2], right, resume=False)
    pd.testing.assert_frame_equal(read_events(left), read_events(right))
    parquet = next((left / "partitions").glob("pair-*/events.parquet"))
    stamp = parquet.stat().st_mtime_ns
    run_experiment(p, workspace[2], left, resume=True)
    assert parquet.stat().st_mtime_ns == stamp
    with pytest.raises(ValueError):
        run_experiment(replace(p, base_seed=5), workspace[2], left, resume=True)
    parquet.write_bytes(b"broken")
    with pytest.raises(ValueError, match="SHA"):
        read_events(left)


def test_missing_partition_and_changed_code_refused(workspace, tmp_path):
    p = protocol(workspace)
    output = tmp_path / "out"
    run_experiment(p, workspace[2], output, resume=False)
    pair = next((output / "partitions").glob("pair-*"))
    (pair / "snapshot.json").unlink()
    with pytest.raises(ValueError, match="komplet"):
        read_events(output)
    run_experiment(p, workspace[2], output, resume=True)
    assert not read_events(output).empty
    manifest = json.loads((output / "run.json").read_text())
    manifest["identity"]["code"]["unexpected.py"] = "modified"
    (output / "run.json").write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="tożsamość"):
        run_experiment(p, workspace[2], output, resume=True)
