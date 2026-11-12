"""Wznowienie musi rozpoznać zmianę silnika i pomocniczego skryptu oceny."""

import pytest

from krakbus.validation import artifacts


def test_runtime_identity_detects_unlisted_transitive_source_change(tmp_path):
    source = tmp_path / "src/krakbus/sim"
    source.mkdir(parents=True)
    (source / "noise.py").write_text("seed = 1\n")
    (source / "params.py").write_text("minimum = 1\n")
    helper = tmp_path / "tools/score.py"
    helper.parent.mkdir()
    helper.write_text("metric = 1\n")
    before = artifacts.runtime_fingerprint(tmp_path, extra_files=("tools/score.py",))
    (source / "noise.py").write_text("seed = 2\n")
    after = artifacts.runtime_fingerprint(tmp_path, extra_files=("tools/score.py",))
    assert before != after
    assert before["src/krakbus/sim/params.py"] == after["src/krakbus/sim/params.py"]
    helper.write_text("metric = 2\n")
    assert after != artifacts.runtime_fingerprint(
        tmp_path, extra_files=("tools/score.py",)
    )
    run = tmp_path / "run"
    artifacts.open_run(run, {"runtime": before}, resume=False)
    with pytest.raises(ValueError):
        artifacts.open_run(run, {"runtime": after}, resume=True)
