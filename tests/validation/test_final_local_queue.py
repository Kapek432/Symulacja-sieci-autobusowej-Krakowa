"""Model lokalny wybieramy dopiero po dwóch zgodnych pełnych restartach."""

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest
import yaml

from krakbus.calib.snapshot import create_snapshot, sha256


def test_queue_rejects_other_worker_before_preparing_local_data(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_locals.py"
    spec = importlib.util.spec_from_file_location("final_locals_guard", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    root = tmp_path / "run"
    training = create_snapshot(root, "training", {}, {}, {})
    create_snapshot(root, "worker", {}, {}, {})
    models = create_snapshot(
        tmp_path,
        "models",
        {
            "training_sha256": sha256(training / "snapshot.json"),
            "worker_sha256": "another-version",
        },
        {},
        {},
    )
    monkeypatch.setattr(
        module.ModelRegistry, "load", lambda *a: SimpleNamespace(excluded_routes=[])
    )
    monkeypatch.setattr(module, "require_loo_freeze", lambda *a: None)
    monkeypatch.setitem(
        sys.modules,
        "prepare_final_local_training",
        SimpleNamespace(
            prepare=lambda *a: pytest.fail("odczyt danych przed kontrolą workera")
        ),
    )
    with pytest.raises(ValueError, match="inny kod"):
        module.run(root, models, tmp_path, 2, 16)


def test_selection_requires_both_complete_budgets_and_same_objective(tmp_path):
    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_locals.py"
    spec = importlib.util.spec_from_file_location("final_locals", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    reports = {}
    for seed, score in [(40301, 2.0), (40302, 1.0)]:
        model = tmp_path / f"route-{seed}.yaml"
        model.write_text(yaml.safe_dump({"provenance": {"best_value": score}}))
        reports[seed] = create_snapshot(
            tmp_path / str(seed),
            "report",
            {
                "model_hashes": {"global.yaml": "global"},
                "results": [
                    {
                        "route_id": "179",
                        "status": "ok",
                        "n_trials": 64,
                        "best_value": score,
                    }
                ],
            },
            {
                "route-179/trials.parquet": pd.DataFrame(
                    {"number": range(64), "state": "COMPLETE", "value": score}
                ),
                "route-179/prepared/objective.parquet": pd.DataFrame({"value": [0.0]}),
            },
            {"route-179/route.yaml": model},
        )
    models, rows = module.select(reports, ["179"], {"global.yaml": "global"})
    assert rows[0]["selected_seed"] == 40302
    assert models == [reports[40302] / "route-179/route.yaml"]
    with pytest.raises(ValueError, match="dwa restarty"):
        module.select({40301: reports[40301]}, ["179"], {"global.yaml": "global"})
    with pytest.raises(ValueError, match="warstwy"):
        module.select(reports, ["179"], {"global.yaml": "other"})
    manifest = reports[40302] / "snapshot.json"
    record = json.loads(manifest.read_text())
    record["metadata"]["results"][0]["n_trials"] = 63
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="budżet"):
        module.select(reports, ["179"], {"global.yaml": "global"})
    record["metadata"]["results"][0]["n_trials"] = 64
    record["metadata"]["results"][0]["status"] = "failed"
    manifest.write_text(json.dumps(record))
    models, rows = module.select(reports, ["179"], {"global.yaml": "global"})
    assert not models
    assert rows[0]["status"] == "needs_retry"
    record["metadata"]["results"][0]["status"] = "ok"
    objective = reports[40302] / "route-179/prepared/objective.parquet"
    pd.DataFrame({"value": [1.0]}).to_parquet(objective, index=False)
    record["files"]["route-179/prepared/objective.parquet"] = sha256(objective)
    manifest.write_text(json.dumps(record))
    with pytest.raises(ValueError, match="różne funkcje"):
        module.select(reports, ["179"], {"global.yaml": "global"})
