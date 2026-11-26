"""Kontrole pochodzenia chronią wcześniejsze wejścia przy rozszerzeniu TEST."""

import json
from pathlib import Path

import pytest

from krakbus.calib.snapshot import sha256

TOOLS = Path(__file__).resolve().parents[2] / "tools/calibration"


def test_extension_keeps_development_roles_and_original_test(monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    from run_extended_test import _check_extension

    base = {
        "calib": ["2026-10-05"],
        "selection": ["2026-11-06"],
        "test": ["2026-11-07", "2026-11-14"],
        "special_test": ["2026-11-11"],
        "excluded": ["2026-11-15"],
    }
    current = {**base, "test": [*base["test"], "2026-11-15"], "excluded": []}
    assert _check_extension(base, current) == ["2026-11-15"]
    with pytest.raises(ValueError, match="kohorta calib"):
        _check_extension(base, {**current, "calib": ["2026-11-15"]})
    with pytest.raises(ValueError, match="późniejsze doby"):
        _check_extension(base, {**current, "test": ["2026-11-14", "2026-11-15"]})


def test_extension_rejects_changed_archived_inputs(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    from extended_test_inputs import source_lineage

    original = tmp_path / "final-v1"
    extension = tmp_path / "final-v1-extended-test"
    selection = {}
    base_days = {
        "calib": ["2026-10-05"],
        "test": ["2026-11-14"],
        "special_test": ["2026-11-11"],
    }

    def manifest(root, folder, files, meta):
        p = root / folder / "snapshot.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"files": files, "metadata": meta}))
        return sha256(p)

    sources = {"archive": "old-hash"}
    selection["raw"] = manifest(original, "raw-inputs", sources, {})
    selection["cohorts"] = manifest(
        original, "cohort-inputs", sources, {"cohorts": base_days}
    )
    extended_raw = manifest(
        extension,
        "raw-inputs",
        {**sources, "new-archive": "new-hash"},
        {"base_raw_sha256": selection["raw"]},
    )
    manifest(
        extension,
        "cohort-inputs",
        sources,
        {
            "base_cohort_sha256": selection["cohorts"],
            "cohorts": {**base_days, "test": ["2026-11-14", "2026-11-15"]},
        },
    )
    assert source_lineage(extension, selection)["raw"] == extended_raw
    manifest(
        extension,
        "raw-inputs",
        {"archive": "replaced-hash"},
        {"base_raw_sha256": selection["raw"]},
    )
    with pytest.raises(ValueError, match="zmieniło zamrożone pliki"):
        source_lineage(extension, selection)


def test_reuse_uses_serialized_protocol_values(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(TOOLS))
    from extended_test_inputs import reuse_prior_days

    day = "2026-11-14"
    base = tmp_path / "final-v1/scenario"
    target = tmp_path / "expanded"
    (base / "partitions").mkdir(parents=True)
    (target / "raw-inputs").mkdir(parents=True)
    (target / "raw-inputs/snapshot.json").write_text(
        json.dumps({"metadata": {"base_raw_sha256": "base"}})
    )
    protocol = {"days": [day], "services": {"124": ("in", "out")}}
    (base / "run.json").write_text(json.dumps({"identity": protocol}))
    reuse_prior_days(target, target / "scenario", protocol, ("services",))
    with pytest.raises(
        ValueError, match="zmiana ustawień przebiegu scenario: services"
    ):
        reuse_prior_days(
            target, target / "scenario", {**protocol, "services": {}}, ("services",)
        )
