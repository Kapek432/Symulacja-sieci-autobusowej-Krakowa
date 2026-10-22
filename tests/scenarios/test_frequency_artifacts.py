from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.protocol import FrequencyChange, Variant
from krakbus.scenarios.runner import protocol_record, run_experiment
from tests.scenarios.test_inputs import protocol


def frequency_protocol(workspace):
    return replace(
        protocol(workspace),
        routes=("A", "B"),
        variants=(
            Variant("baseline"),
            Variant("reblock_control", frequency=FrequencyChange(("A",), "control")),
        ),
    )


def test_variant_plans_archived_once(workspace, tmp_path):
    from krakbus.scenarios.runner import read_variant_plan

    p = frequency_protocol(workspace)
    run = tmp_path / "run"
    run_experiment(p, workspace[2], run)
    path = run / f"partitions/inputs/plans/{p.days[0]}/reblock_control.parquet"
    assert path.is_file()
    assert len(read_variant_plan(run, p.days[0], "reblock_control")) == 18
    stamp = path.stat().st_mtime_ns
    run_experiment(p, workspace[2], run, resume=True)
    assert path.stat().st_mtime_ns == stamp


def test_resume_rejects_changed_plan(workspace, tmp_path):
    p = frequency_protocol(workspace)
    run = tmp_path / "run"
    run_experiment(p, workspace[2], run)
    path = run / f"partitions/inputs/plans/{p.days[0]}/reblock_control.parquet"
    frame = pd.read_parquet(path)
    frame.loc[0, "arr_s"] += 1
    frame.to_parquet(path, index=False)
    with pytest.raises(ValueError, match="SHA"):
        run_experiment(p, workspace[2], run, resume=True)


def test_report_rejects_replaced_valid_parquet(workspace, tmp_path):
    from krakbus.scenarios.report import render_report, write_metrics

    p = frequency_protocol(workspace)
    run = tmp_path / "run"
    run_experiment(p, workspace[2], run)
    write_metrics(run, p)
    path = run / f"partitions/inputs/plans/{p.days[0]}/reblock_control.parquet"
    frame = pd.read_parquet(path)
    frame.loc[0, "arr_s"] += 1
    frame.to_parquet(path, index=False)
    with pytest.raises(ValueError, match="SHA"):
        render_report(run, p)


def test_s1_s2_protocol_compatibility(workspace):
    record = protocol_record(protocol(workspace))
    assert "references" not in record
    assert all("frequency" not in v for v in record["variants"])


def test_frequency_reserves_use_actual_network(workspace, tmp_path):
    p = frequency_protocol(workspace)
    run = tmp_path / "actual"
    run_experiment(p, workspace[2], run)
    diagnostic = pd.read_parquet(
        run / f"partitions/pair-{p.days[0]}-0000/reserve.parquet"
    )
    assert diagnostic.query("variant == 'baseline'").eligible.sum() == 2
    assert diagnostic.query("variant == 'reblock_control'").eligible.sum() == 1
