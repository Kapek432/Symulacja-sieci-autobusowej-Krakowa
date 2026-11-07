"""Gates pełnego eksperymentu i niezmienne partycje na małych danych."""

import json
from types import SimpleNamespace

import pytest
import yaml

from krakbus.scenarios import new_line_runner as runner
from krakbus.validation.artifacts import completed_partition
from tests.scenarios.test_new_line_schedule import inputs
from tests.sim.conftest import zero_model


@pytest.fixture
def small(monkeypatch, tmp_path):
    n, d, p = inputs()
    d.update(days=[n.service_date], calib_days=["other"], model={}, donor_routes=["A"])
    d["settings"].update(
        headways_s=[900],
        strengthening_every=[None, 1],
        budget_tolerance=0.05,
        min_turnaround_s=360.0,
        replications=30,
        smoke_replications=1,
        base_seed=7501,
        model_bundles=["frequent"],
        bootstrap_seed=7521,
        min_travel_s=1.0,
        gamma=0.0,
        bin_s=7200,
    )
    source = tmp_path / "design.yaml"
    source.write_text("design: fixed\n")
    cfg = tmp_path / "config.yaml"
    cfg.write_text(yaml.safe_dump({"scenarios": {"new_line": d["settings"]}}))
    monkeypatch.setattr(runner, "load_new_line_design", lambda path: dict(d))
    monkeypatch.setattr(
        runner,
        "_prepare",
        lambda raw, settings: (
            SimpleNamespace(
                networks={n.service_date: n}, fingerprints={"source": "one"}
            ),
            zero_model(min_travel_s=1.0),
            {"A": "group:frequent"},
            {"frequent": zero_model(min_travel_s=1.0)},
            p,
            {},
        ),
    )
    return tmp_path, source, cfg


def invoke(small, mode="audit", **kwargs):
    root, d, c = small
    return runner.run_new_line(root / mode, design=d, config=c, mode=mode, **kwargs)


def test_audit_writes_plans_without_des(small, monkeypatch):
    monkeypatch.setattr(
        runner, "run_chronological", lambda *a: pytest.fail("audit called DES")
    )
    out = invoke(small)
    assert completed_partition(out, "plans")
    assert not (out / "checks.json").exists()


def test_full_requires_compatible_complete_smoke(small):
    with pytest.raises(ValueError, match="smoke"):
        invoke(small, "full")


def test_resume_rejects_changed_source_code_or_config(small):
    invoke(small)
    _root, _d, c = small
    c.write_text(c.read_text() + "\n# changed\n")
    with pytest.raises(ValueError, match="tożsamość"):
        invoke(small, resume=True)


def test_resume_does_not_rewrite_completed_partition(small):
    out = invoke(small, "smoke")
    path = (
        out
        / "partitions"
        / f"{json.loads((out / 'run.json').read_text())['identity']['days'][0]}-0000"
        / "snapshot.json"
    )
    before = path.stat().st_mtime_ns
    invoke(small, "smoke", resume=True)
    assert path.stat().st_mtime_ns == before
    assert json.loads((out / "checks.json").read_text())["complete"]


def test_partial_partition_never_counts_complete(small):
    out = invoke(small)
    part = out / "partitions" / "partial"
    part.mkdir()
    (part / "metrics.parquet").write_text("bad")
    assert not completed_partition(out, "partial")


def test_invalid_chronology_blocks_full(small, monkeypatch):
    import numpy as np

    monkeypatch.setattr(
        runner,
        "run_chronological",
        lambda net, *a: np.full(len(net.stop_times), np.nan),
    )
    with pytest.raises(ValueError, match="chronolog"):
        invoke(small, "smoke")
    assert not (small[0] / "smoke" / "checks.json").exists()


def test_empty_control_exactly_reproduces_baseline(small):
    out = invoke(small, "smoke")
    checks = json.loads((out / "checks.json").read_text())
    assert checks["original_trajectory_max_error_s"] < 1e-6


def test_materialize_uses_only_selected_valid_days(small):
    from dataclasses import replace

    _root, d, c = small
    raw = runner.load_new_line_design(d)
    settings = runner._settings(c)
    raw["settings"] = settings
    source, _base, _origins, bundles, p, _sources = runner._prepare(raw, settings)
    original = next(iter(source.networks.values()))
    source.networks["calib"] = replace(original, service_date="calib")
    plans, _ = runner._materialize(source, p, raw, bundles, settings)
    assert {key[0] for key in plans} == set(raw["days"])


def test_full_accepts_unchanged_smoke_with_tuple_model_periods(small, monkeypatch):
    smoke = invoke(small, "smoke")

    def reached_simulation(*args):
        raise RuntimeError("full simulation reached")

    monkeypatch.setattr(runner, "run_chronological", reached_simulation)
    with pytest.raises(RuntimeError, match="full simulation reached"):
        invoke(small, "full", smoke_reference=smoke)


def test_initial_dwell_is_part_of_turnaround_minimum():
    import numpy as np

    from krakbus.scenarios.new_line_audit import audit_trajectory
    from krakbus.sim.chronological import run_chronological
    from krakbus.sim.noise import draw_noise
    from tests.sim.operational_fixtures import operational_net

    n = operational_net(starts=(25200, 25380), blocks=["b", "b"])
    n.stop_times.loc[3, "arr_s"] = 25350.0
    m = zero_model(min_travel_s=1.0)
    delay = run_chronological(n, np.arange(2), draw_noise(n, m, 17), m, {})
    assert audit_trajectory(n, delay, m)["turnaround_violations"] == 0


def test_route_metrics_include_travel_and_trip_duration(small):
    import pandas as pd

    out = invoke(small, "smoke")
    rows = pd.read_parquet(next((out / "partitions").glob("*-0000/routes.parquet")))
    assert {
        "mean_segment_travel_s",
        "p90_segment_travel_s",
        "mean_trip_duration_s",
        "p90_trip_duration_s",
    } <= set(rows.columns)


def test_full_rejects_changed_identity_after_successful_smoke(small):
    smoke = invoke(small, "smoke")
    _root, _design, config = small
    config.write_text(config.read_text() + "\n# different revision\n")
    with pytest.raises(ValueError, match="smoke"):
        invoke(small, "full", smoke_reference=smoke)
