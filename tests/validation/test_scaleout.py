import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from krakbus.calib.registry import ModelRegistry
from krakbus.calib.snapshot import create_snapshot, sha256
from krakbus.validation.scaleout import build_registry, coverage, rank_routes


def training():
    return pd.DataFrame(
        {
            "route_id": ["A", "A", "B", "Z"],
            "partition": ["calib", "calib", "calib", "valid"],
            "arr_delay_s": [0.0, 1.0, 2.0, 9999.0],
        }
    )


def route_artifact(
    tmp_path, registry: Path, route="A", bad_hash=False, wrong_days=False
):
    reg = ModelRegistry.load(registry)
    hashes = {**reg.hashes, "global.yaml": "wrong"} if bad_hash else reg.hashes
    prepared = create_snapshot(
        tmp_path,
        "prepared",
        {
            "contract": {
                "global_group_hashes": hashes,
                "route": route,
                "parameter_space": "route",
            }
        },
        {},
        {},
    )
    local = yaml.safe_load((registry / "groups.yaml").read_text())["groups"]["pooled"]
    payload = {
        "schema_version": 1,
        "route_id": route,
        "params": local,
        "provenance": {
            "model_hashes": hashes,
            "best_value": 1.0,
            "fit_prepared_sha256": sha256(prepared / "snapshot.json"),
        },
    }
    source = tmp_path / "route.yaml"
    source.write_text(yaml.safe_dump(payload))
    training_manifest = tmp_path / "training.json"
    identity = yaml.safe_load((registry / "global.yaml").read_text())["calibration"][
        "calibration_identity"
    ]
    if wrong_days:
        identity["days"] = ["2026-09-01"]
    training_manifest.write_text(
        json.dumps(
            {
                "metadata": {"split": {"calib": identity["days"]}},
                "files": identity["files"],
            }
        )
    )
    root = create_snapshot(
        tmp_path,
        "report",
        {
            "model_hashes": hashes,
            "results": [{"route_id": route, "status": "ok", "best_value": 1.0}],
        },
        {},
        {
            "inputs/training-snapshot.json": training_manifest,
            f"route-{route}/route.yaml": source,
            f"route-{route}/prepared/snapshot.json": prepared / "snapshot.json",
        },
    )
    return root / f"route-{route}/route.yaml"


def test_group_fallback_not_counted_as_calibrated(workspace):
    result = coverage(training(), workspace[1])
    assert not result.calibrated.any()
    assert result.loc[result.route_id.eq("A"), "n_good"].tolist() == [2]


def test_ranking_uses_only_calib():
    result = rank_routes(training(), 0.5)
    assert result.route_id.tolist() == ["A", "B"]
    assert result.n_good.tolist() == [2, 1]
    assert result.selected.tolist() == [True, False]


def test_route_publish_refuses_wrong_global_hash(workspace, tmp_path):
    source = route_artifact(tmp_path, workspace[1], bad_hash=True)
    with pytest.raises(ValueError, match="global|warstw"):
        build_registry(workspace[1], [source], tmp_path / "published")


def test_loo_freeze_before_batch(workspace, tmp_path):
    source = route_artifact(tmp_path, workspace[1], route="X")
    with pytest.raises(ValueError, match="leave-line-out"):
        build_registry(workspace[1], [source], tmp_path / "published")


def test_verified_route_counts_but_does_not_publish_into_active_registry(
    workspace, tmp_path
):
    source = route_artifact(tmp_path, workspace[1])
    registry = build_registry(workspace[1], [source], tmp_path / "published")
    result = coverage(training(), registry)
    assert result.loc[result.route_id.eq("A"), "calibrated"].tolist() == [True]
    assert result.loc[result.route_id.eq("A"), "event_share"].iloc[0] == pytest.approx(
        2 / 3
    )
    assert not (workspace[1] / "routes/A.yaml").exists()


def test_route_publish_refuses_other_training_days(workspace, tmp_path):
    source = route_artifact(tmp_path, workspace[1], wrong_days=True)
    with pytest.raises(ValueError, match="danych treningowych"):
        build_registry(workspace[1], [source], tmp_path / "published")
