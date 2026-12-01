from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.protocol import SegmentShock, Variant
from krakbus.scenarios.report import render_report, write_metrics
from krakbus.scenarios.runner import protocol_record, run_experiment
from tests.scenarios.test_inputs import protocol


def test_s2_outputs_exposure_profiles_and_map(workspace, tmp_path):
    p = replace(
        protocol(workspace),
        variants=(
            Variant("baseline"),
            Variant("shock", shocks=(SegmentShock("s2", "s3", 21600, 22500, 120),)),
        ),
    )
    out = tmp_path / "s2"
    run_experiment(p, workspace[2], out)
    analysis = write_metrics(out, p)
    assert (out / "partitions/inputs/stops.parquet").is_file()
    assert (out / "partitions/pair-2026-10-14-0000/exposure.parquet").is_file()
    assert not pd.read_parquet(analysis / "impact-profiles.parquet").empty
    summary = pd.read_parquet(analysis / "summary.parquet")
    assert summary.metric.eq("affected_courses").any()
    page = render_report(out, p)
    assert (page.parent / "shock-map.png").is_file()
    assert (page.parent / "shock-recovery.png").is_file()
    assert "independent" in page.read_text()
    assert "S1 zmienia" not in page.read_text()


def test_audit_rejects_no_active_exposure(workspace):
    p = replace(
        protocol(workspace),
        variants=(
            Variant("baseline"),
            Variant("shock", shocks=(SegmentShock("s2", "s3", 0, 900, 120),)),
        ),
    )
    with pytest.raises(ValueError, match="ekspon"):
        load_scenario_inputs(p, workspace[2])


def test_s1_manifest_has_no_new_default_fields(workspace):
    record = protocol_record(protocol(workspace))
    assert "impact" not in record
    assert all("shocks" not in v for v in record["variants"])


def test_report_rejects_valid_but_replaced_map_inputs(workspace, tmp_path):
    from tests.validation.conftest import amended_snapshot

    p = replace(
        protocol(workspace),
        variants=(
            Variant("baseline"),
            Variant("shock", shocks=(SegmentShock("s2", "s3", 21600, 22500, 120),)),
        ),
    )
    out = tmp_path / "s2"
    run_experiment(p, workspace[2], out)
    write_metrics(out, p)
    inputs = out / "partitions/inputs"
    archived = tmp_path / "old-inputs"
    inputs.rename(archived)

    def move_stops(name, frame):
        if name == "stops.parquet":
            frame["stop_lon"] = frame.stop_lon + 0.5
        return frame

    amended_snapshot(archived, inputs, change_table=move_stops)
    with pytest.raises(ValueError, match="wejści"):
        render_report(out, p)
