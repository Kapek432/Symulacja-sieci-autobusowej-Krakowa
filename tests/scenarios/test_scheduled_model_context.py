"""Nowe scenariusze wymagają jawnej, zgodnej tożsamości modelu."""

from dataclasses import replace

import pytest

from krakbus.scenarios import threshold_inputs
from tests.sim.conftest import zero_model


def test_scheduled_context_accepts_only_explicit_matching_new_policy():
    raw = {
        "model": {
            "revision": "scheduled-start-v2",
            "min_travel_s": 1.0,
            "not_before_schedule": True,
        }
    }
    model = zero_model(min_travel_s=1.0)
    threshold_inputs._check_model_context(raw, model)
    for changed in [
        replace(model, not_before_schedule=False),
        replace(model, min_travel_s=None),
        replace(model, min_travel_s=2.0),
        replace(model, gamma=1.0),
    ]:
        with pytest.raises(ValueError, match="kontekst"):
            threshold_inputs._check_model_context(raw, changed)


def test_historical_context_does_not_silently_accept_new_minimum():
    with pytest.raises(ValueError, match="kontekst"):
        threshold_inputs._check_model_context(
            {"model": {}}, zero_model(min_travel_s=1.0)
        )
    with pytest.raises(ValueError, match="kontekst"):
        threshold_inputs._check_model_context(
            {"model": {}}, zero_model(min_travel_s=None)
        )
    threshold_inputs._check_model_context(
        {"model": {}}, zero_model(min_travel_s=None, not_before_schedule=False)
    )


def test_design_loader_accepts_explicit_scheduled_revision(tmp_path):
    import yaml

    from krakbus.config import ROOT

    raw = yaml.safe_load((ROOT / "docs/experiments/REZERWA_PROTOKOL.yaml").read_text())
    raw["model"].update(
        revision="scheduled-start-v2", min_travel_s=1.0, not_before_schedule=True
    )
    path = tmp_path / "design.yaml"
    path.write_text(yaml.safe_dump(raw))
    assert threshold_inputs.load_design(path)["model"]["not_before_schedule"] is True
    raw["model"].pop("revision")
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError):
        threshold_inputs.load_design(path)


def test_frozen_scope_does_not_expand_with_new_registry():
    from krakbus.scenarios.threshold_inputs import scope_routes

    assert scope_routes(
        {"network_routes": ["123", "179"]},
        "network27",
        ["123", "179", "300"],
        ["123", "179", "300"],
    ) == ["123", "179"]
    assert scope_routes({}, "network27", ["179", "300"], ["179"]) == ["179"]
    assert scope_routes(
        {"network_routes": ["179"]}, "city_active_per_day", ["179", "300"], ["179"]
    ) == ["179", "300"]


def test_scheduled_reference_requires_exact_hash(tmp_path):
    import json

    from krakbus.calib.snapshot import sha256
    from krakbus.scenarios.threshold_inputs import scenario_reference

    (tmp_path / "run.json").write_text(json.dumps({"identity": {}}))
    raw = {"model": {"revision": "scheduled-start-v2"}}
    with pytest.raises(ValueError, match="referenc"):
        scenario_reference(raw, "c3", tmp_path, "old")
    raw["references"] = {
        "c3": {"path": str(tmp_path), "sha256": sha256(tmp_path / "run.json")}
    }
    assert scenario_reference(raw, "c3", tmp_path, "old") == (
        tmp_path,
        sha256(tmp_path / "run.json"),
    )
    raw["references"]["c3"]["sha256"] = "changed"
    with pytest.raises(ValueError, match="referenc"):
        scenario_reference(raw, "c3", tmp_path, "old")


def test_cascade_resume_rejects_changed_design_before_using_old_panels(
    tmp_path, monkeypatch
):
    import json
    from types import SimpleNamespace

    import yaml

    from krakbus.scenarios import cascade_runner
    from krakbus.validation.artifacts import open_run

    reference = tmp_path / "c4"
    reference.mkdir()
    (reference / "run.json").write_text(
        json.dumps({"identity": {"inputs": {}, "seeds": [1]}})
    )
    from krakbus.calib.snapshot import sha256

    (reference / "checks.json").write_text(
        json.dumps(
            {"full_n_complete": True, "run_sha256": sha256(reference / "run.json")}
        )
    )
    design = tmp_path / "design.yaml"
    raw = {
        "days": ["2026-10-06"],
        "scopes": ["network27"],
        "network_routes": ["179"],
        "model": {"revision": "scheduled-start-v2"},
        "references": {
            "c4": {"path": str(reference), "sha256": sha256(reference / "run.json")}
        },
    }
    design.write_text(yaml.safe_dump(raw))
    monkeypatch.setattr(
        cascade_runner, "load_design", lambda path: yaml.safe_load(path.read_text())
    )
    monkeypatch.setattr(
        cascade_runner,
        "prepare_inputs",
        lambda raw: (
            SimpleNamespace(fingerprints={}),
            SimpleNamespace(model=zero_model()),
            {},
            (),
        ),
    )
    monkeypatch.setattr(cascade_runner, "verify_snapshot", lambda path: {"files": {}})

    class StopAfterIdentity(Exception):
        pass

    def capture(output, identity, *, resume):
        open_run(output, identity, resume=resume)
        raise StopAfterIdentity

    monkeypatch.setattr(cascade_runner, "open_run", capture)
    output = tmp_path / "out"
    with pytest.raises(StopAfterIdentity):
        cascade_runner.run_cascades(output, mode="audit", design=design)
    raw["network_routes"] = ["179", "139"]
    design.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError):
        cascade_runner.run_cascades(output, mode="audit", design=design, resume=True)
