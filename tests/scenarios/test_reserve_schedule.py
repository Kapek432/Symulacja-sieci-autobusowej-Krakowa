from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.reserve_schedule import materialize_reserve
from krakbus.sim.chronological import run_chronological
from krakbus.sim.noise import draw_noise
from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def test_reserve_changes_real_gaps_preserves_keys_and_accounts_vehicle_hours():
    net = operational_net(starts=(25200, 25800, 26400), blocks=["b"] * 3)
    before_trips, before_rows = (
        net.trips.copy(deep=True),
        net.stop_times.copy(deep=True),
    )
    variant, lineage, blocks = materialize_reserve(net, zero_model(), 2)
    # Każda przerwa 480 s ma 60 s minimum i 420 s rezerwy.
    np.testing.assert_allclose(lineage.shift_s, [0, 420, 840])
    np.testing.assert_allclose(variant.trips.layover_in_s.iloc[1:], [900, 900])
    assert blocks.span_change_s.sum() == 840
    assert (lineage.new_gap_s - lineage.original_gap_s).sum() == 840
    assert variant.trips.index.equals(net.trips.index)
    pd.testing.assert_frame_equal(
        variant.stop_times[["trip_id", "stop_sequence", "t_s"]],
        net.stop_times[["trip_id", "stop_sequence", "t_s"]],
    )
    np.testing.assert_allclose(
        variant.stop_times.dep_s - variant.stop_times.arr_s,
        net.stop_times.dep_s - net.stop_times.arr_s,
    )
    pd.testing.assert_frame_equal(net.trips, before_trips)
    pd.testing.assert_frame_equal(net.stop_times, before_rows)


def test_control_normalizes_short_gap_including_initial_dwell():
    net = operational_net(starts=(25200, 25330, 25930), blocks=["b"] * 3)
    net.stop_times.loc[3, "arr_s"] = 25230  # Pierwszy postój następcy100 s.
    model = zero_model(min_travel_s=1)
    variant, lineage, blocks = materialize_reserve(net, model, 1)
    np.testing.assert_allclose(lineage.shift_s, [0, 90, 90])
    assert lineage.normalized.tolist() == [False, True, False]
    assert variant.stop_times.arr_s.iloc[3] == variant.trips.end_s.iloc[0]
    assert blocks.span_change_s.sum() == 90
    delay = run_chronological(
        variant, np.arange(3), draw_noise(variant, model, 3), model, {}
    )
    assert np.isfinite(delay).all()


def test_zero_reserve_preserves_floor_and_independent_roots():
    net = operational_net(starts=(25200, 25800, 30000), blocks=["b", "b", "c"])
    variant, lineage, _ = materialize_reserve(net, zero_model(), 0)
    assert variant.trips.layover_in_s.iloc[1] == 60
    np.testing.assert_allclose(lineage.shift_s, [0, -420, 0])
    assert variant.trips.prev_trip.equals(net.trips.prev_trip)


@pytest.mark.parametrize("factor", [-1, np.nan, np.inf])
def test_invalid_factor_refused(factor):
    with pytest.raises(ValueError, match="mnożnik"):
        materialize_reserve(operational_net(), zero_model(), factor)


def test_inconsistent_parent_and_schedule_refused():
    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    for bad in [
        replace(net, trips=net.trips.assign(prev_trip=[None, "missing"])),
        replace(net, trips=net.trips.assign(layover_in_s=[np.nan, 1])),
        replace(net, stop_times=net.stop_times.assign(t_s=10)),
    ]:
        with pytest.raises(ValueError):
            materialize_reserve(bad, zero_model(), 1)


def test_audit_archives_plan_resume_and_detects_corruption(
    workspace, tmp_path, monkeypatch
):
    from types import SimpleNamespace

    from krakbus.calib.snapshot import create_snapshot, sha256
    from krakbus.scenarios import reserve_audit

    snapshot, registry, _ = workspace
    frozen = create_snapshot(
        tmp_path,
        "registry-frozen-c2",
        {"accepted_routes": ["A"]},
        {},
        {p.name: p for p in registry.glob("*.yaml")},
    )
    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    raw = {
        "days": [net.service_date],
        "layover_factors": [1, 2],
        "model": {
            k: {"path": str(path), "sha256": sha256(path / "snapshot.json")}
            for k, path in [
                ("training", snapshot),
                ("evaluation", snapshot),
                ("registry", frozen),
            ]
        },
    }
    inputs = SimpleNamespace(
        networks={net.service_date: net}, fingerprints={"fixture": "frozen"}
    )
    monkeypatch.setattr(reserve_audit, "load_design", lambda p: raw)
    monkeypatch.setattr(
        reserve_audit,
        "prepare_inputs",
        lambda d: (inputs, SimpleNamespace(model=zero_model()), {}, ()),
    )
    design = tmp_path / "design.yaml"
    design.write_text("fixture: frozen\n")
    run = tmp_path / "audit"
    reserve_audit.audit_reserve(design, run)
    summary = pd.read_parquet(
        run / f"partitions/{net.service_date}-m2/summary.parquet"
    ).iloc[0]
    assert summary.vehicle_span_change_h == 420 / 3600
    assert summary.schedule_overlaps == 0
    files = {
        p: p.stat().st_mtime_ns for p in (run / "partitions").rglob("*") if p.is_file()
    }
    reserve_audit.audit_reserve(design, run, resume=True)
    assert all(p.stat().st_mtime_ns == t for p, t in files.items())
    (run / f"partitions/{net.service_date}-m2/lineage.parquet").write_bytes(b"changed")
    with pytest.raises(ValueError, match="SHA"):
        reserve_audit.audit_reserve(design, run, resume=True)
