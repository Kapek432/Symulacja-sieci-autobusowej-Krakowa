import json
from dataclasses import replace

import pytest

from krakbus.scenarios.report import render_report, write_metrics
from krakbus.scenarios.runner import run_experiment
from tests.scenarios.test_inputs import protocol


def test_report_and_recompute_without_simulation(workspace, tmp_path):
    p = protocol(workspace)
    output = tmp_path / "run"
    run_experiment(p, workspace[2], output)
    analysis = write_metrics(output, p)
    assert (analysis / "summary.csv").is_file()
    page = render_report(output, p)
    text = page.read_text()
    assert "SMOKE" in text
    assert "Monte Carlo" in text
    assert "przebudowy rozkładu" in text
    assert "losowo przychodzących" in text
    assert (page.parent / "effects.png").is_file()
    assert (page.parent / "sigma-position.png").is_file()
    assert write_metrics(output, p) == analysis
    with pytest.raises(ValueError, match="protok"):
        write_metrics(output, replace(p, base_seed=22))
    manifest = json.loads((output / "run.json").read_text())
    assert manifest["identity"]["protocol"]["smoke"] is True


def test_imported_metric_source_change_creates_new_analysis(
    workspace, tmp_path, monkeypatch
):
    from krakbus.scenarios import report

    p = protocol(workspace)
    output = tmp_path / "run"
    run_experiment(p, workspace[2], output)
    root = tmp_path / "source"
    helper = root / "src/krakbus/validation/loops.py"
    helper.parent.mkdir(parents=True)
    helper.write_text("# original metric implementation\n")
    monkeypatch.setattr(report, "ROOT", root, raising=False)
    before = write_metrics(output, p)
    helper.write_text("# revised metric implementation\n")
    after = write_metrics(output, p)
    assert after != before
    assert (before / "snapshot.json").exists()
