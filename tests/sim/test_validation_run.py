from dataclasses import asdict, replace
from types import SimpleNamespace

import pandas as pd
import pytest

from krakbus.calib.context import CalibrationContext
from krakbus.calib.fit import fit_study, parameter_values
from krakbus.calib.objective import FrozenObjective
from krakbus.calib.snapshot import create_snapshot, sha256, verify_snapshot
from krakbus.calib.summary import Settings
from krakbus.calib.validation import runtime_identity, validate_run
from krakbus.sim.params import DEFAULT_SIM_CONFIG, load_sim_config
from krakbus.sim.run import simulate


def test_legacy_runtime_ignores_unimported_interaction_extension_but_protects_noise():
    from krakbus.calib.validation import check_runtime

    archived = runtime_identity()
    archived["code"].pop("src/krakbus/sim/interactions.py", None)
    check_runtime(archived)
    archived["code"]["src/krakbus/sim/noise.py"] = "changed"
    with pytest.raises(ValueError, match="runtime"):
        check_runtime(archived)


def fixture_fit(tmp_path, small_net, monkeypatch):
    net = replace(small_net, service_date="2026-10-07")
    cfg = load_sim_config()
    ev, _ = simulate(net, cfg, ["A", "B"], "test", 0, "fast", None)
    ev = ev.assign(arr_good=True, dep_good=True)
    chains = pd.DataFrame(
        columns=["service_date", "trip_id", "next_trip_id", "follows_block"]
    )
    snapshot = create_snapshot(
        tmp_path,
        "training",
        {
            "split": {
                "calib": ["2026-10-05", "2026-10-06"],
                "valid": [net.service_date],
            },
            "settings": asdict(Settings(min_n=1)),
            "routes": ["A", "B"],
            "config": {"data": {"timezone": "Europe/Warsaw"}},
        },
        {
            f"raw/events/{net.service_date}.parquet": ev,
            f"raw/chains/{net.service_date}.parquet": chains,
        },
        {"sim.yaml": DEFAULT_SIM_CONFIG},
    )
    features = pd.DataFrame(
        {"value": [0.0] * 4, "scale": [5.0] * 4, "weight": [0.25] * 4},
        index=[f"segment/A/poza/q{q}" for q in ["0.1", "0.5", "0.9", "0.95"]],
    )
    context = SimpleNamespace(
        sim_config=cfg, evaluate=lambda *args: features[["value"]].copy()
    )
    config = {
        "seeds": [1, 2],
        "sampler_seed": 1,
        "startup_trials": 1,
        "bounds": {
            k: {"low": v - 1, "high": v + 1} for k, v in parameter_values(cfg).items()
        },
    }
    fit = tmp_path / "fit"
    fit_study(
        context,
        FrozenObjective(features),
        config,
        {
            "route": "A",
            "snapshot_sha256": sha256(snapshot / "snapshot.json"),
            **runtime_identity(),
        },
        fit,
        1,
        resume=False,
    )
    static = tmp_path / "static"
    static.mkdir()
    (static / "GTFS_KRK_A_test.zip").write_bytes(b"fixture")
    monkeypatch.setattr("krakbus.calib.validation.load_schedule", lambda _: object())
    monkeypatch.setattr("krakbus.calib.validation.index_schedule", lambda x: x)
    monkeypatch.setattr("krakbus.calib.validation.build_network", lambda *args: net)
    return snapshot, fit, static


def test_separate_validation_is_immutable_and_can_reload_without_pipeline(
    small_net, tmp_path, monkeypatch
):
    snapshot, fit, static = fixture_fit(tmp_path, small_net, monkeypatch)
    before = sha256(fit / "best.yaml")
    output = tmp_path / "validation"
    validate_run(snapshot, fit, output, static_dir=static)
    meta = verify_snapshot(output)["metadata"]
    assert meta["report"]["days"] == ["2026-10-07"]
    assert meta["report"]["complete"]
    assert meta["report"]["baseline_distance"] == meta["report"]["fitted_distance"]
    assert sha256(fit / "best.yaml") == before
    with pytest.raises(ValueError):
        validate_run(snapshot, fit, output, static_dir=static)
    (static / "GTFS_KRK_A_test.zip").unlink()
    ctx = CalibrationContext.load(output, ["A"], partition="valid")
    assert set(ctx.networks) == {"2026-10-07"}
    with pytest.raises(ValueError, match="partition"):
        CalibrationContext.load(output, ["A"])


def test_tampered_model_rejected_before_valid_read(small_net, tmp_path, monkeypatch):
    snapshot, fit, static = fixture_fit(tmp_path, small_net, monkeypatch)
    import yaml

    raw = yaml.safe_load((fit / "best.yaml").read_text())
    raw["model"]["eta"]["scale_s"] += 1
    (fit / "best.yaml").write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="trial"):
        validate_run(snapshot, fit, tmp_path / "validation", static_dir=static)
    assert not (tmp_path / "validation").exists()


@pytest.mark.parametrize("change", ["missing_trip", "stop_id", "route_id"])
def test_changed_gtfs_cannot_shrink_or_change_validation_support(
    small_net, tmp_path, monkeypatch, change
):
    snapshot, fit, static = fixture_fit(tmp_path, small_net, monkeypatch)
    net = replace(small_net, service_date="2026-10-07")
    if change == "missing_trip":
        net = replace(
            net,
            trips=net.trips.drop(index="A2"),
            stop_times=net.stop_times.loc[net.stop_times.trip_id.ne("A2")],
        )
    elif change == "stop_id":
        stops = net.stop_times.copy()
        stops.loc[stops.trip_id.eq("A2"), "stop_id"] = "changed"
        net = replace(net, stop_times=stops)
    else:
        trips = net.trips.copy()
        trips.loc["A2", "route_id"] = "C"
        net = replace(net, trips=trips)
    monkeypatch.setattr("krakbus.calib.validation.build_network", lambda *args: net)
    with pytest.raises(ValueError, match="GTFS"):
        validate_run(snapshot, fit, tmp_path / "validation", static_dir=static)
    assert not (tmp_path / "validation").exists()


def test_route_aware_fit_selection_is_validated(small_net, tmp_path, monkeypatch):
    from krakbus.calib.fit import RouteSpace

    snapshot, old_fit, static = fixture_fit(tmp_path, small_net, monkeypatch)
    cfg = load_sim_config()
    features = pd.read_parquet(old_fit / "prepared/objective.parquet").set_index(
        "feature"
    )
    settings = verify_snapshot(old_fit / "prepared")["metadata"]["settings"]
    context = SimpleNamespace(
        sim_config=cfg, evaluate=lambda *args: features[["value"]].copy()
    )
    fit = tmp_path / "route-fit"
    fit_study(
        context,
        FrozenObjective(features),
        settings,
        {
            "route": "A",
            "parameter_space": "route",
            "snapshot_sha256": sha256(snapshot / "snapshot.json"),
            **runtime_identity(),
        },
        fit,
        1,
        resume=False,
        space=RouteSpace("A"),
    )
    assert "A" in load_sim_config(fit / "best.yaml").model.routes
    output = tmp_path / "route-validation"
    validate_run(snapshot, fit, output, static_dir=static)
    assert verify_snapshot(output)["metadata"]["report"]["complete"]
