from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.scenarios.reserve_smoke import paired_smoke
from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def fixture():
    net = operational_net(starts=(24600, 26400, 28000), blocks=["a", "a", "b"])
    net.trips.loc["T2", "route_id"] = "B"
    model = zero_model(min_travel_s=1)
    variants = {m: materialize_reserve(net, model, m)[0] for m in [0.25, 1, 2]}
    noise = draw_noise(
        max(variants.values(), key=lambda n: n.stop_times.dep_s.max()), model, 17
    )
    raw = {
        "window_s": [25200, 27000],
        "metric_horizon_s": [25200, 82800],
        "affected_threshold_s": 30,
        "sensitivity_thresholds_s": [10, 60],
    }
    source = {"anchor_route": "A", "from_stop": "s0", "to_stop": "s1"}
    return net, model, variants, noise, raw, source


def test_changed_exposure_zero_dose_and_frozen_original_cohort():
    net, model, variants, noise, raw, source = fixture()
    tables = paired_smoke(
        net, variants, model, noise, None, ["A", "B"], source, raw, save_events=True
    )
    diag = tables["chronology.parquet"].query("amplitude_s == 300").set_index("factor")
    assert diag.direct_courses.to_dict() == {0.25: 0, 1: 1, 2: 0}
    assert diag.nominal_dose_s.to_dict() == {0.25: 0, 1: 300, 2: 0}
    assert diag.exposure_out.to_dict() == {0.25: 1, 1: 0, 2: 1}
    assert diag.negative_travel_count.eq(0).all() and diag.overlapping_trips.eq(0).all()
    metrics = tables["metrics.parquet"]
    affected = metrics.query(
        "contrast=='shock' and metric=='affected_courses' and threshold_s==30 and amplitude_s==300"
    ).set_index("factor")
    assert affected.value.to_dict() == {0.25: 0, 1: 1, 2: 0}
    assert affected.n.eq(
        2
    ).all()  # T1 pozostaje w kohorcie nawet po wyjściu z okna szoku.
    clock = metrics.query(
        "contrast=='reserve_clock' and metric=='mean_extra_s' and threshold_s==30"
    ).set_index("factor")
    assert clock.loc[0.25, "value"] < 0 and clock.loc[2, "value"] > 0
    events = tables["events.parquet"]
    assert len(events) == 18 and events.factor.eq(1).all()
    assert events.loc[events.trip_id.eq("T2"), "arr_delay_s"].eq(0).all()


def test_original_cohort_retained_after_variant_passes_metric_end():
    net, model, variants, noise, raw, source = fixture()
    raw = raw | {"metric_horizon_s": [25200, 27000]}
    result = paired_smoke(net, variants, model, noise, None, ["A", "B"], source, raw)
    assert result["metrics.parquet"].n.eq(1).all()
    assert variants[2].trips.loc["T1", "start_s"] > 27000


def test_cut_predecessor_uses_shifted_plan_and_same_bank_residual():
    net, model, variants, noise, raw, source = fixture()
    net.trips.loc["T0", "route_id"] = "B"
    variants = {m: materialize_reserve(net, model, m)[0] for m in [0.25, 1, 2]}
    ends = pd.Series({"T0": 900.0})
    result = paired_smoke(net, variants, model, noise, ends, ["A"], source, raw)
    diag = result["chronology.parquet"]
    assert diag.boundary_checked.eq(1).all()
    assert diag.minimum_turnaround_violations.eq(0).all()


def test_common_field_horizon_and_order_are_required():
    net, model, variants, noise, raw, source = fixture()
    with pytest.raises(ValueError, match="pole u"):
        paired_smoke(
            net,
            variants,
            model,
            replace(noise, u=noise.u[:, :1]),
            None,
            ["A"],
            source,
            raw,
        )
    bad = variants | {
        2: replace(variants[2], stop_times=variants[2].stop_times.iloc[::-1])
    }
    with pytest.raises(ValueError, match="kolejności"):
        paired_smoke(net, bad, model, noise, None, ["A"], source, raw)


def test_runner_draws_one_field_at_longest_horizon_and_preserves_resume(
    workspace, tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from krakbus.calib.context import CalibrationContext
    from krakbus.calib.snapshot import create_snapshot, sha256
    from krakbus.scenarios import reserve_smoke
    from krakbus.scenarios.protocol import replication_seeds

    snapshot, registry, _ = workspace
    frozen = create_snapshot(
        tmp_path,
        "c2-smoke-registry",
        {"accepted_routes": ["A"]},
        {},
        {p.name: p for p in registry.glob("*.yaml")},
    )
    net, model, _, _, raw, source = fixture()
    raw = raw | {
        "days": [net.service_date],
        "layover_factors": [1, 2],
        "base_seed": 408,
        "scopes": ["city_active_per_day", "network27"],
        "sources": [source, source | {"anchor_route": "B"}],
        "model": {
            k: {"path": str(path), "sha256": sha256(path / "snapshot.json")}
            for k, path in [
                ("training", snapshot),
                ("evaluation", snapshot),
                ("registry", frozen),
            ]
        },
    }
    bank = SimpleNamespace(
        table=pd.DataFrame({"end_delay_s": []}),
        draw=lambda n, r, s: pd.Series(dtype=float),
    )
    inputs = SimpleNamespace(
        networks={net.service_date: net},
        boundary=bank,
        fingerprints={"fixture": "fixed"},
    )
    monkeypatch.setattr(reserve_smoke, "load_design", lambda p: raw)
    monkeypatch.setattr(
        reserve_smoke,
        "prepare_inputs",
        lambda r: (
            inputs,
            SimpleNamespace(model=model),
            {"A": "route", "B": "group"},
            ("A",),
        ),
    )
    calls = []

    def record_draw(net, model, seed):
        calls.append((net.stop_times.dep_s.max(), seed))
        return draw_noise(net, model, seed)

    monkeypatch.setattr(reserve_smoke, "draw_noise", record_draw)
    design = tmp_path / "design.yaml"
    design.write_text("fixture: frozen\n")
    run = tmp_path / "smoke"
    reserve_smoke.run_smoke(design, run)
    expected = materialize_reserve(net, model, 2)[0].stop_times.dep_s.max()
    assert calls == [
        (
            expected,
            CalibrationContext.day_seed(
                replication_seeds(408, 30)[0], net.service_date
            ),
        )
    ]
    files = {
        p: p.stat().st_mtime_ns for p in (run / "partitions").rglob("*") if p.is_file()
    }
    reserve_smoke.run_smoke(design, run, resume=True)
    assert all(p.stat().st_mtime_ns == mtime for p, mtime in files.items())
    damaged = next((run / "partitions").glob("*/chronology.parquet"))
    damaged.write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA"):
        reserve_smoke.run_smoke(design, run, resume=True)
