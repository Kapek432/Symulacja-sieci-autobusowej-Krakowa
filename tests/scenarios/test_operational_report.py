import pandas as pd
import pytest

from krakbus.scenarios.report import render_report, write_metrics
from krakbus.scenarios.runner import run_experiment
from tests.scenarios.test_operational_runner import operational_protocol


@pytest.mark.parametrize("family", ["holding", "priority"])
def test_operational_report_and_missing_support(frozen_workspace, tmp_path, family):
    protocol = operational_protocol(frozen_workspace, family)
    config = tmp_path / "config.yaml"
    config.write_text("{}")
    run = tmp_path / "run"
    run_experiment(protocol, config, run)
    analysis = write_metrics(run, protocol)
    summary = pd.read_parquet(analysis / "summary.parquet")
    assert "scope_id" in summary
    assert "route:A" in set(summary.scope_id)
    assert (
        summary.query("metric == 'hold_total_s' and variant == 'baseline'")
        .iloc[0]
        .value
        == 0.0
    )
    page = render_report(run, protocol)
    assert (page.parent / "operational-sensitivity.png").is_file()
    assert "warunkowe" in page.read_text()
    assert "reference" in page.read_text()
    assert write_metrics(run, protocol) == analysis
