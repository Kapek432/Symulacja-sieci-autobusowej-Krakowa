import pytest

from krakbus.validation.inputs import load_inputs
from krakbus.validation.protocol import load_protocol
from tests.validation.conftest import amended_snapshot


def test_refuses_valid_in_training(workspace, tmp_path):
    snapshot, registry, config = workspace
    bad = amended_snapshot(
        snapshot,
        tmp_path / "overlap",
        change_metadata=lambda m: m["split"]["calib"].extend(m["split"]["valid"]),
    )
    with pytest.raises(ValueError, match="calib.*valid"):
        load_inputs(bad, registry, load_protocol(config))


def test_refuses_changed_gtfs(workspace, tmp_path):
    snapshot, registry, config = workspace

    def shift(name, table):
        if name.startswith("network/2026-10-14/") and name.endswith(
            "stop_times.parquet"
        ):
            table["arr_s"] += 60
        return table

    bad = amended_snapshot(snapshot, tmp_path / "gtfs", change_table=shift)
    with pytest.raises(ValueError, match="GTFS"):
        load_inputs(bad, registry, load_protocol(config))


def test_keys_include_service_date(workspace):
    snapshot, registry, config = workspace
    inputs = load_inputs(snapshot, registry, load_protocol(config))
    assert inputs.stops.stop_id.tolist() == ["s1", "s2", "s3", "s4", "x1", "x2"]
    train = inputs.training.loc[inputs.training.trip_id.eq("A0")]
    valid = inputs.observed.loc[inputs.observed.trip_id.eq("A0")]
    assert train.service_date.unique().tolist() == ["2026-10-13"]
    assert valid.service_date.unique().tolist() == ["2026-10-14"]
    assert len(train) == len(valid) == 4
    assert inputs.boundary.table.service_date.unique().tolist() == ["2026-10-13"]


def test_inactive_route_has_status(workspace):
    snapshot, registry, config = workspace
    inputs = load_inputs(snapshot, registry, load_protocol(config))
    inactive = inputs.statuses.loc[inputs.statuses.route_id.eq("Z")]
    assert inactive.status.tolist() == ["inactive"]
    assert inactive.n_planned.tolist() == [0]


def test_refuses_duplicate_seeds(workspace):
    import yaml

    _, _, config = workspace
    raw = yaml.safe_load(config.read_text())
    raw["validation"]["seeds"] = [1, 1]
    config.write_text(yaml.safe_dump(raw))
    with pytest.raises(ValueError, match="seed"):
        load_protocol(config)


def test_training_keeps_departure_only_starts(workspace, tmp_path):
    import yaml

    from krakbus.calib.leave_line_out import calibration_identity
    from krakbus.calib.snapshot import verify_snapshot

    snapshot, registry, config = workspace

    def departure_only(name, table):
        if name == "raw/events/2026-10-13.parquet":
            first = table.stop_sequence.astype(int).eq(1)
            table.loc[first, "arr_delay_s"] = float("nan")
            table.loc[first, "arr_good"] = False
        return table

    changed = amended_snapshot(
        snapshot, tmp_path / "departure", change_table=departure_only
    )
    raw = yaml.safe_load((registry / "global.yaml").read_text())
    raw["calibration"]["calibration_identity"] = calibration_identity(
        verify_snapshot(changed)
    )
    (registry / "global.yaml").write_text(yaml.safe_dump(raw))
    inputs = load_inputs(changed, registry, load_protocol(config))
    starts = inputs.training.loc[inputs.training.position.eq(0)]
    assert len(starts) == 5
    assert starts.arr_delay_s.isna().all()
    assert starts.dep_delay_s.notna().all()
