import copy
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_matched_reference_separates_reserve_and_shock():
    from krakbus.scenarios.threshold_metrics import measure_effect

    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    selected = np.arange(2)
    base = np.full(6, 100.0)
    same_reserve = np.full(6, 200.0)
    effect = measure_effect(
        net,
        selected,
        same_reserve + 20,
        same_reserve,
        {"T0"},
        [10, 30, 60],
        [25200, 82800],
    )
    wrong = measure_effect(
        net, selected, same_reserve + 20, base, {"T0"}, [30], [25200, 82800]
    )
    assert (
        effect.loc[
            effect.metric.eq("affected_courses") & effect.threshold_s.eq(30), "value"
        ].item()
        == 0
    )
    assert (
        effect.loc[
            effect.metric.eq("affected_courses") & effect.threshold_s.eq(10), "value"
        ].item()
        == 2
    )
    assert wrong.loc[wrong.metric.eq("affected_courses"), "value"].item() == 2


def test_outside_selected_graph_not_counted_as_descendant():
    from krakbus.scenarios.threshold_metrics import measure_effect

    net = operational_net(starts=(25200, 25800, 26400), blocks=["b", "b", "b"])
    # Pominięty bezpośredni poprzednik przecina graf, mimo tego samego block_key.
    sel = np.array([0, 2])
    base = np.full(9, np.nan)
    base[:3] = 0
    base[6:] = 0
    effect = base.copy()
    effect[:3] += 100
    result = measure_effect(net, sel, effect, base, {"T0"}, [30], [25200, 82800])
    assert result.loc[result.metric.eq("reachable_successors"), "value"].item() == 0
    assert result.loc[result.metric.eq("direct_affected"), "value"].item() == 1
    assert result.loc[result.metric.eq("affected_fraction"), "value"].item() == 0.5


def test_negative_effect_or_nonfinite_selected_refused():
    from krakbus.scenarios.threshold_metrics import measure_effect

    net = operational_net(starts=(25200,))
    with pytest.raises(ValueError, match="ujemn"):
        measure_effect(
            net,
            np.array([0]),
            np.full(3, -1.0),
            np.zeros(3),
            {"T0"},
            [30],
            [25200, 82800],
        )
    with pytest.raises(ValueError, match="skończ"):
        measure_effect(
            net,
            np.array([0]),
            np.full(3, np.nan),
            np.zeros(3),
            {"T0"},
            [30],
            [25200, 82800],
        )


def test_chronology_detects_negative_travel_and_overlap():
    from krakbus.scenarios.threshold_metrics import chronology_audit

    net = operational_net(starts=(25200, 25330), blocks=["b", "b"])
    delay = np.array([0.0, -100.0, 200.0, 0.0, 0.0, 0.0])
    result = chronology_audit(net, np.arange(2), delay)
    assert result["negative_travel_count"] == 1
    assert result["overlapping_trips"] == 1


def test_grid_preserves_crn_and_identity():
    from krakbus.scenarios.threshold_runner import simulate_grid

    net = operational_net(starts=(25200, 25330), blocks=["b", "b"])
    model = zero_model()
    from krakbus.sim.params import SimConfig

    cfg = SimConfig({"pilot": ["A"]}, model, "observed", 1)
    noise = replace(draw_noise(net, model, 17), eta=np.array([200.0, 0, 0, 0, 0, 0]))
    raw = {
        "layover_factors": [0.5, 1.0],
        "shock_delays_s": [0, 120],
        "window_s": [25200, 26100],
        "metric_horizon_s": [25200, 82800],
        "affected_threshold_s": 30,
        "sensitivity_thresholds_s": [10, 60],
    }
    src = {"from_stop": "s0", "to_stop": "s1", "anchor_route": "A"}
    metrics, diag, events = simulate_grid(
        net, cfg, noise, pd.Series(dtype=float), ["A"], src, raw, save_events=True
    )
    assert len(diag) == 5
    identity = events.loc[events.cell.eq("identity")].arr_delay_s.to_numpy()
    baseline = events.loc[events.cell.eq("m1-a0")].arr_delay_s.to_numpy()
    np.testing.assert_array_equal(identity, baseline)
    zero = metrics.loc[metrics.amplitude_s.eq(0) & metrics.contrast.eq("shock")]
    assert zero.loc[zero.metric.eq("affected_courses"), "value"].eq(0).all()
    assert set(metrics.contrast) == {"shock", "reserve", "total"}


def test_bootstrap_missing_days_and_adjacent_pairing():
    from krakbus.scenarios.threshold_report import summarize_grid

    records = []
    for day in ["d1", "d2"]:
        for rep in range(3):
            for factor in [0.5, 1.0]:
                records.append(
                    {
                        "scope": "city",
                        "source": "x",
                        "service_date": day,
                        "replication": rep,
                        "factor": factor,
                        "amplitude_s": 120,
                        "threshold_s": 30,
                        "metric": "affected_fraction",
                        "contrast": "shock",
                        "value": factor + rep,
                    }
                )
    raw = {
        "days": ["d1", "d2"],
        "replications": 3,
        "bootstrap": {"seed": 1421, "resamples": 100, "confidence": 0.95},
    }
    table = pd.DataFrame(records)
    summary, adj = summarize_grid(table, raw)
    assert (
        adj.effect.eq(0.5).all()
        and adj.ci_low.eq(0.5).all()
        and adj.ci_high.eq(0.5).all()
    )
    table.loc[0, "value"] = np.nan
    summary, _ = summarize_grid(table, raw)
    assert pd.isna(summary.loc[summary.factor.eq(0.5), "value"].item())
    with pytest.raises(ValueError, match="komplet"):
        summarize_grid(table.iloc[1:], raw)


def test_input_loader_checks_sha_and_uses_cached_full_network(
    workspace, tmp_path, monkeypatch
):
    import yaml

    from krakbus.calib.snapshot import create_snapshot, sha256
    from krakbus.scenarios import threshold_inputs
    from tests.sim.conftest import DATE

    snapshot, registry, config = workspace
    global_path = registry / "global.yaml"
    historical = yaml.safe_load(global_path.read_text())
    historical["model"]["not_before_schedule"] = False
    global_path.write_text(yaml.safe_dump(historical))
    frozen_registry = create_snapshot(
        tmp_path,
        "registry-frozen",
        {"accepted_routes": ["A"]},
        {},
        {p.name: p for p in registry.glob("*.yaml")},
    )
    raw = {
        "days": [DATE],
        "model": {
            k: {"path": str(path), "sha256": sha256(path / "snapshot.json")}
            for k, path in [
                ("training", snapshot),
                ("evaluation", snapshot),
                ("registry", frozen_registry),
            ]
        },
    }
    monkeypatch.setattr(threshold_inputs, "DEFAULT_CONFIG", config)
    inputs, cfg, origins, accepted = threshold_inputs.prepare_inputs(raw)
    assert "Z" not in origins
    assert set(inputs.networks[DATE].trips.route_id).issubset(origins)
    assert inputs.fingerprints["gtfs"] == {}
    assert accepted == ("A",)
    wrong = copy.deepcopy(raw)
    wrong["model"]["evaluation"]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="SHA"):
        threshold_inputs.prepare_inputs(wrong)
    # Istniejące źródła zachowują swój zapis, niezależnie od wyników loadera.
    assert (
        yaml.safe_load((frozen_registry / "global.yaml").read_text())["model"]["gamma"]
        == cfg.model.gamma
    )


def test_design_requires_smoke_for_small_n(tmp_path):
    import yaml

    from krakbus.config import ROOT
    from krakbus.scenarios.threshold_inputs import load_design

    raw = yaml.safe_load((ROOT / "docs/experiments/REZERWA_PROTOKOL.yaml").read_text())
    raw["replications"] = 1
    path = tmp_path / "smoke.yaml"
    path.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="smoke"):
        load_design(path)
    raw["smoke"] = True
    path.write_text(yaml.safe_dump(raw))
    assert load_design(path)["replications"] == 1


def test_report_refuses_missing_or_damaged_partition(tmp_path):
    import json

    from krakbus.scenarios.threshold_report import write_report
    from krakbus.validation.artifacts import open_run, write_partition

    raw = {
        "scopes": ["city"],
        "sources": [{"anchor_route": "A"}],
        "days": ["d1"],
        "replications": 1,
    }
    run = tmp_path / "run"
    open_run(run, {"protocol": raw}, resume=False)
    write_partition(run, "inputs", {"plan.parquet": pd.DataFrame({"x": [1]})})
    with pytest.raises(ValueError, match="niekomplet"):
        write_report(run, raw)
    (run / "partitions/inputs/plan.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA"):
        write_report(run, raw)
    assert json.loads((run / "run.json").read_text())["identity"]["protocol"] == raw


def test_run_resume_rejects_policy_change_and_preserves_partitions(
    workspace, tmp_path, monkeypatch
):
    import json
    from types import SimpleNamespace

    from krakbus.calib.snapshot import create_snapshot, sha256
    from krakbus.scenarios import threshold_runner
    from krakbus.sim.params import SimConfig
    from tests.sim.conftest import DATE

    snapshot, registry, _ = workspace
    frozen = create_snapshot(
        tmp_path,
        "registry-copy",
        {"accepted_routes": ["A"]},
        {},
        {p.name: p for p in registry.glob("*.yaml")},
    )
    net = operational_net(starts=(25200, 25330), blocks=["b", "b"])
    model = zero_model()
    cfg = SimConfig({"pilot": ["A"]}, model, "observed", 0)

    class Bank:
        table = pd.DataFrame({"end_delay_s": [0.0]})

        def draw(self, net, routes, seed):
            return pd.Series(dtype=float)

    inputs = SimpleNamespace(
        networks={DATE: net}, boundary=Bank(), fingerprints={"fixture": "fixed"}
    )
    monkeypatch.setattr(
        threshold_runner,
        "prepare_inputs",
        lambda raw: (inputs, cfg, {"A": "route"}, ("A",)),
    )
    raw = {
        "model": {
            k: {"path": str(path), "sha256": sha256(path / "snapshot.json")}
            for k, path in [
                ("training", snapshot),
                ("evaluation", snapshot),
                ("registry", frozen),
            ]
        },
        "days": [DATE],
        "scopes": ["city_active_per_day"],
        "sources": [{"anchor_route": "A", "from_stop": "s0", "to_stop": "s1"}],
        "window_s": [25200, 26100],
        "metric_horizon_s": [25200, 82800],
        "layover_factors": [0.5, 1.0],
        "shock_delays_s": [0, 120],
        "affected_threshold_s": 30,
        "sensitivity_thresholds_s": [10, 60],
        "base_seed": 408,
        "replications": 1,
        "full_events_replications": [0],
    }
    design = tmp_path / "design.yaml"
    design.write_text("fixture: immutable\n")
    run = tmp_path / "run"
    threshold_runner.run_grid(raw, design, run)
    files = list((run / "partitions").rglob("*"))
    before = {str(p): p.stat().st_mtime_ns for p in files if p.is_file()}
    threshold_runner.run_grid(raw, design, run, resume=True)
    assert all(Path(p).stat().st_mtime_ns == mtime for p, mtime in before.items())
    changed = raw | {"base_seed": 999}
    with pytest.raises(ValueError, match="tożsamość"):
        threshold_runner.run_grid(changed, design, run, resume=True)
    assert (
        json.loads((run / "run.json").read_text())["identity"]["protocol"]["base_seed"]
        == 408
    )


def test_metadata_source_change_between_prepare_and_copy_refused(
    workspace, tmp_path, monkeypatch
):
    # Pełny test zapisu wyżej; tu wiążemy kontrakt kopiowania bez symulacji.
    from krakbus.calib.snapshot import sha256
    from krakbus.validation.artifacts import open_run, write_partition

    source = tmp_path / "model.yaml"
    source.write_text("x: 1\n")
    expected = sha256(source)
    run = tmp_path / "run"
    open_run(run, {"sources": {"model.yaml": expected}}, resume=False)
    source.write_text("x: 2\n")
    with pytest.raises(ValueError, match="rewizja"):
        write_partition(
            run,
            "inputs",
            {},
            sources={"model.yaml": source},
            expected_sources={"model.yaml": expected},
        )
    assert not (run / "partitions/inputs").exists()
