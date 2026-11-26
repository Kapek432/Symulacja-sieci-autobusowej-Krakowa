"""Rozdział eksperymentów i ponawianie publikacji po awarii zapisu."""

import importlib.util
import json
from pathlib import Path

import pytest

from krakbus.calib.snapshot import sha256

SCRIPT = Path(__file__).parents[2] / "tools/unity/finalize_demo_packages.py"


def module():
    spec = importlib.util.spec_from_file_location("final_publication", SCRIPT)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def package(tmp_path):
    source = tmp_path / "source"
    source.mkdir()
    (source / "network.json").write_text("{}")
    (source / "control.jsonl").write_text('{"t": 1}\n')
    meta = {
        "source": "sim",
        "selected_model_sha256": "model",
        "sha256": sha256(source / "control.jsonl"),
    }
    (source / "control.meta.json").write_text(json.dumps(meta))
    record = {
        "service_date": "2026-11-09",
        "seed": 60101,
        "files": {p.name: sha256(p) for p in source.iterdir()},
    }
    (source / "manifest.json").write_text(json.dumps(record))
    return source


def test_different_experiments_do_not_share_unity_pair_id(tmp_path):
    pub = module()
    source = package(tmp_path)
    a = tmp_path / "a"
    b = tmp_path / "b"
    pub.publish_package(source, a, {"control.meta.json": "city-incident"})
    pub.publish_package(source, b, {"control.meta.json": "reserve-decision"})
    read = lambda p: json.loads((p / "control.meta.json").read_text())[
        "scenario_pair_id"
    ]
    assert read(a) != read(b)


def test_interrupted_copy_keeps_source_and_previous_target_retryable(
    tmp_path, monkeypatch
):
    pub = module()
    source = package(tmp_path)
    original = {p.name: p.read_bytes() for p in source.iterdir()}
    target = tmp_path / "target"
    target.mkdir()
    (target / "previous").write_text("valid previous package")
    copy = pub.shutil.copy2
    count = 0

    def failing_copy(*args, **kwargs):
        nonlocal count
        count += 1
        if count == 3:
            raise OSError("disk write failed")
        return copy(*args, **kwargs)

    monkeypatch.setattr(pub.shutil, "copy2", failing_copy)
    with pytest.raises(OSError):
        pub.publish_package(source, target, {"control.meta.json": "city-incident"})
    assert {p.name: p.read_bytes() for p in source.iterdir()} == original
    assert (target / "previous").read_text() == "valid previous package"
    monkeypatch.setattr(pub.shutil, "copy2", copy)
    pub.publish_package(source, target, {"control.meta.json": "city-incident"})
    assert {p.name: p.read_bytes() for p in source.iterdir()} == original
    header = json.loads((target / "control.meta.json").read_text())
    assert header["sha256"] == sha256(target / "control.jsonl")
    # Powtórne uruchomienie nie potrzebuje nowego eksportu ani obliczeń.
    pub.publish_package(source, target, {"control.meta.json": "city-incident"})
