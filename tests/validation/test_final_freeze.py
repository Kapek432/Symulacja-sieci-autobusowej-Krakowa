"""Końcowe kohorty zależą od jakości i dat, nie od błędów modeli."""

import pandas as pd
import pytest

from krakbus.config import load_config


def decision():
    return {
        "calib_window": ["2026-10-05", "2026-10-25"],
        "selection_window": ["2026-10-26", "2026-11-06"],
        "test_window": ["2026-11-07", "2026-11-14"],
        "latest_candidate_service_date": "2026-11-14",
    }


def days():
    return pd.DataFrame(
        [
            {
                "service_date": d,
                "status": s,
                "n_events": 1000,
                "max_gap_min": gap,
                "data_until": until,
                "calendar_stamp": "20261113",
            }
            for d, s, gap, until in [
                ("2026-10-05", "complete", 1, "2026-10-07T04:00:00+02:00"),
                ("2026-10-30", "complete", 1, "2026-11-01T04:00:00+01:00"),
                ("2026-11-07", "complete", 1, "2026-11-09T04:00:00+01:00"),
                ("2026-11-09", "complete", 1, "2026-11-11T04:00:00+01:00"),
                ("2026-11-10", "special", 1, "2026-11-12T04:00:00+01:00"),
                ("2026-11-11", "special", 45, "2026-11-13T04:00:00+01:00"),
                ("2026-11-14", "provisional", 1, "2026-11-15T01:00:00+01:00"),
                ("2026-11-15", "complete", 1, "2026-11-17T04:00:00+01:00"),
            ]
        ]
    )


def test_split_respects_fixed_windows_special_quality_and_night_completion():
    from krakbus.validation.final_freeze import qualify_days

    frame = qualify_days(days(), decision(), load_config()).set_index("service_date")
    assert frame.loc["2026-10-05", "cohort"] == "calib"
    assert frame.loc["2026-10-30", "cohort"] == "selection"
    assert frame.loc["2026-11-07", "cohort"] == "test"
    assert frame.loc["2026-11-07", "day_type"] == "weekend"
    assert frame.loc["2026-11-09", "day_type"] == "weekday"
    assert frame.loc["2026-11-10", "cohort"] == "special_test"
    assert frame.loc["2026-11-11", "cohort"] == "excluded"
    assert frame.loc["2026-11-14", "cohort"] == "excluded"
    assert frame.loc["2026-11-15", "cohort"] == "excluded"


def test_overlap_or_duplicate_service_days_never_get_frozen():
    from krakbus.validation.final_freeze import qualify_days

    raw = decision()
    raw["test_window"] = ["2026-11-06", "2026-11-14"]
    with pytest.raises(ValueError, match="nakłada"):
        qualify_days(days(), raw, load_config())
    frame = pd.concat([days(), days().iloc[:1]])
    with pytest.raises(ValueError, match="powtórzone"):
        qualify_days(frame, decision(), load_config())


def test_model_error_columns_cannot_affect_eligibility():
    from krakbus.validation.final_freeze import qualify_days

    a = qualify_days(days(), decision(), load_config())
    b = qualify_days(days().assign(model_rmse_s=1e9), decision(), load_config())
    pd.testing.assert_frame_equal(a, b)


def test_route_qualification_counts_finite_arrivals_and_distinct_training_days():
    from krakbus.validation.final_freeze import qualify_routes

    frame = pd.DataFrame(
        [
            (route, day, delay)
            for route, day, delays in [
                ("124", "2026-10-05", [0, 10]),
                ("124", "2026-10-06", [20]),
                ("704", "2026-10-05", [10, 20, 30]),
                ("301", "2026-10-05", [float("nan"), float("inf"), 1]),
            ]
            for delay in delays
        ],
        columns=["route_id", "service_date", "arr_delay_s"],
    )
    result = qualify_routes(
        frame,
        ["124", "301", "704", "999"],
        ["2026-10-05", "2026-10-06"],
        min_events=3,
        min_days=2,
    ).set_index("route_id")
    assert result.loc["124", "status"] == "eligible"
    assert result.loc["704", "status"] == "low_days"
    assert result.loc["301", "status"] == "low_n"
    assert result.loc["301", "n_good"] == 1
    assert result.loc["999", "status"] == "no_observations"
    with pytest.raises(ValueError, match="spoza CALIB"):
        qualify_routes(frame, ["124"], ["2026-10-05"])


def workflow_tool():
    import importlib.util
    from pathlib import Path

    path = Path(__file__).resolve().parents[2] / "tools/calibration/run_final_freeze.py"
    spec = importlib.util.spec_from_file_location("final_workflow", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("joint_required", [False, True])
@pytest.mark.parametrize("symlink_worker", [False, True])
def test_layers_use_selected_fit_frozen_config_and_stop_for_joint_refit(
    tmp_path, monkeypatch, joint_required, symlink_worker
):
    import json
    from pathlib import Path

    from krakbus.calib.snapshot import create_snapshot, sha256

    module = workflow_tool()
    root = tmp_path / "run"
    config_dir = tmp_path / "external-protocol"
    config_dir.mkdir()
    config = config_dir / "calibration.yaml"
    config.write_text("calibration: {groups: {default_trials: 96}}\n")
    training = create_snapshot(root, "training", {}, {}, {})
    if symlink_worker:
        worker = create_snapshot(tmp_path, "canonical-worker", {}, {}, {})
        (root / "worker").symlink_to(worker, target_is_directory=True)
    else:
        worker = create_snapshot(root, "worker", {}, {}, {})
    fit = root / "corridor/seed-40102"
    fit.mkdir(parents=True)
    (fit / "best.yaml").write_text("model: {}\n")
    calls = []
    gates = []
    monkeypatch.setattr(module, "verify_training_inputs", lambda *a: gates.append(a))
    monkeypatch.setattr(
        module,
        "select_corridor",
        lambda *a: {"selected_seed": 40102, "model_sha256": sha256(fit / "best.yaml")},
    )

    def run(command, **kwargs):
        calls.append(command)
        assert kwargs["cwd"] == worker
        assert kwargs["env"]["PYTHONPATH"] == str(worker / "src")
        assert command[command.index("--snapshot") + 1] == str(training)
        assert command[command.index("--fit") + 1] == str(fit)
        frozen_config = Path(command[command.index("--config") + 1])
        assert frozen_config.read_bytes() == config.read_bytes()
        assert frozen_config.is_relative_to(root)
        target = Path(command[command.index("--output") + 1])
        create_snapshot(
            target,
            "report",
            {"requires_joint_nuisance_fit": joint_required},
            {},
            {
                "inputs/model.yaml": fit / "best.yaml",
                "inputs/config.yaml"
                if target.name == "interactions"
                else "source/config.yaml": frozen_config,
            },
        )

    monkeypatch.setattr(module.subprocess, "run", run)
    if joint_required:
        with pytest.raises(ValueError, match="wspólnego refitu"):
            module.run_layers(root, config_dir)
        assert len(calls) == 1
        assert (
            json.loads((root / "fit-progress.json").read_text())["status"] == "failed"
        )
    else:
        module.run_layers(root, config_dir)
        assert len(calls) == 2
        assert "interaction_study" in calls[0][2]
        assert "group_fit" in calls[1][2]
        module.run_layers(root, config_dir)
        assert len(calls) == 2
        foreign_config = root / "groups/report/source/config.yaml"
        foreign_config.write_text("foreign: true\n")
        manifest = root / "groups/report/snapshot.json"
        record = json.loads(manifest.read_text())
        record["files"]["source/config.yaml"] = sha256(foreign_config)
        manifest.write_text(json.dumps(record))
        with pytest.raises(ValueError, match="konfiguracja raportu"):
            module.run_layers(root, config_dir)
        config.write_text("calibration: {groups: {default_trials: 1}}\n")
        with pytest.raises(ValueError, match="zmienione wejścia"):
            module.run_layers(root, config_dir)
        assert len(calls) == 2
    assert gates


def test_observation_config_uses_protocol_directory_and_separate_data_root(tmp_path):
    import yaml

    from krakbus.config import DEFAULT_CONFIG

    module = workflow_tool()
    root = tmp_path / "run"
    raw = root / "raw-inputs"
    settings = raw / "configuration"
    settings.mkdir(parents=True)
    (settings / "config.yaml").write_bytes(DEFAULT_CONFIG.read_bytes())
    target = tmp_path / "protocol"
    path = module.observations_config(root, raw, config_dir=target)
    cfg = yaml.safe_load(path.read_text())
    assert path == target / "observations.yaml"
    assert cfg["data"]["processed_dir"] == str(root / "observations")
    assert cfg["days"]["split_file"] is None
    assert (
        path.read_bytes()
        == module.observations_config(root, raw, config_dir=target).read_bytes()
    )


def test_existing_raw_snapshot_rejects_changed_decision(tmp_path):
    from krakbus.calib.snapshot import create_snapshot, sha256

    module = workflow_tool()
    decision = tmp_path / "decision.yaml"
    decision.write_text("version: v1\n")
    create_snapshot(
        tmp_path, "raw-inputs", {"decision_sha256": sha256(decision)}, {}, {}
    )
    assert module.prepare_sources(tmp_path, decision) == tmp_path / "raw-inputs"
    decision.write_text("version: v2\n")
    with pytest.raises(ValueError, match="zmieniona decyzja"):
        module.prepare_sources(tmp_path, decision)


def test_corridor_selection_requires_complete_frozen_budgets(tmp_path):
    import json

    from krakbus.calib.snapshot import create_snapshot

    module = workflow_tool()
    for seed in [1, 2]:
        p = tmp_path / f"seed-{seed}"
        p.mkdir()
        (p / "best.yaml").write_text("model: {}\n")
        (p / "result.json").write_text(
            json.dumps(
                {"n_trials": 128 if seed == 1 else 127, "best_value": float(seed)}
            )
        )
        pd.DataFrame(
            {"number": range(128), "state": "COMPLETE", "value": float(seed)}
        ).to_parquet(p / "trials.parquet", index=False)
        create_snapshot(p, "prepared", {"kind": "fit-test"}, {}, {})
    with pytest.raises(ValueError, match="budżet"):
        module.select_corridor(tmp_path, [1, 2], 128)
    (tmp_path / "seed-2/result.json").write_text(
        json.dumps({"n_trials": 128, "best_value": 2.0})
    )
    result = module.select_corridor(tmp_path, [1, 2], 128)
    assert result["selected_seed"] == 1
    assert len(result["model_sha256"]) == 64


def test_training_gate_rejects_changed_split_and_changed_working_events(tmp_path):
    import yaml

    from krakbus.calib.snapshot import create_snapshot, sha256

    module = workflow_tool()
    root = tmp_path / "run"
    cfg = tmp_path / "config"
    cfg.mkdir()
    obs = root / "observations"
    (obs / "events").mkdir(parents=True)
    (obs / "chains").mkdir()
    files = {}
    for kind in ["events", "chains"]:
        p = obs / kind / "2026-10-05.parquet"
        p.write_bytes(b"frozen-event-data")
        files[f"{kind}/2026-10-05.parquet"] = p
    cohorts = {
        "calib": ["2026-10-05"],
        "selection": ["2026-10-30"],
        "test": ["2026-11-09"],
    }
    snap = create_snapshot(root, "cohort-inputs", {"cohorts": cohorts}, {}, files)
    public = cfg / "split.yaml"
    public.write_text(
        yaml.safe_dump(
            {"snapshot_sha256": sha256(snap / "snapshot.json"), "cohorts": cohorts}
        )
    )
    assert module.verify_training_inputs(root, cfg) == cohorts["calib"]
    altered = {**cohorts, "calib": ["2026-11-09"]}
    public.write_text(
        yaml.safe_dump(
            {"snapshot_sha256": sha256(snap / "snapshot.json"), "cohorts": altered}
        )
    )
    with pytest.raises(ValueError, match="podział"):
        module.verify_training_inputs(root, cfg)
    public.write_text(
        yaml.safe_dump(
            {"snapshot_sha256": sha256(snap / "snapshot.json"), "cohorts": cohorts}
        )
    )
    (obs / "events/2026-10-05.parquet").write_bytes(b"changed-event-data")
    with pytest.raises(ValueError, match="obserwacje"):
        module.verify_training_inputs(root, cfg)
    (obs / "events/2026-10-05.parquet").write_bytes(b"frozen-event-data")
    wrong = tmp_path / "wrong.parquet"
    wrong.write_bytes(b"other-training-input")
    create_snapshot(
        root,
        "training",
        {"split": {"calib": cohorts["calib"]}},
        {},
        {
            "raw/events/2026-10-05.parquet": wrong,
            "raw/chains/2026-10-05.parquet": files["chains/2026-10-05.parquet"],
        },
    )
    with pytest.raises(ValueError, match="trening"):
        module.verify_training_inputs(root, cfg)


def test_corridor_configs_are_frozen_even_outside_repository(tmp_path):
    module = workflow_tool()
    outside = tmp_path / "outside"
    outside.mkdir()
    config = outside / "calibration.yaml"
    config.write_text("sampler_seed: 1\n")
    copies = module.freeze_corridor_configs(tmp_path / "run", {1: config})
    assert copies[1].read_bytes() == config.read_bytes()
    config.write_text("sampler_seed: 2\n")
    with pytest.raises(ValueError, match="zmienione wejścia"):
        module.freeze_corridor_configs(tmp_path / "run", {1: config})
