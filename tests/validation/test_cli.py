import pandas as pd

from krakbus.validation.cli import execute


def test_cli_runs_comparison_and_resumes(workspace, tmp_path):
    snapshot, registry, config = workspace
    output = tmp_path / "run"
    execute(snapshot, registry, output, config, resume=False, stage="compare")
    metrics = output / "partitions/compare/metrics.parquet"
    original = metrics.read_bytes()
    frame = pd.read_parquet(metrics)
    assert frame.loc[frame.metric.eq("rmse_s"), "value"].tolist() == [0.0]
    execute(snapshot, registry, output, config, resume=True, stage="compare")
    assert metrics.read_bytes() == original


def test_audit_keeps_model_and_code_provenance_copies(workspace, tmp_path):
    snapshot, registry, config = workspace
    output = tmp_path / "run"
    execute(snapshot, registry, output, config, resume=False, stage="audit")
    copied = output / "partitions/audit/models/global.yaml"
    assert copied.read_bytes() == (registry / "global.yaml").read_bytes()
    assert (output / "partitions/audit/code/src/krakbus/validation/cli.py").is_file()


def test_all_exports_portable_report(workspace, tmp_path):
    snapshot, registry, config = workspace
    output = tmp_path / "run"
    execute(snapshot, registry, output, config, resume=False, stage="all")
    assert (output / "reports/final/index.html").is_file()
    assert (output / "reports/final/maps/valid-2026-10-14-w3-m3.html").is_file()
    assert (output / "reports/final/figures/marey-valid-2026-10-14-A-s1.png").is_file()


def test_inactive_scope_is_a_completed_empty_assessment(workspace, tmp_path):
    import yaml

    snapshot, registry, config = workspace
    raw = yaml.safe_load(config.read_text())
    raw["validation"]["routes"] = ["Z"]
    config.write_text(yaml.safe_dump(raw))
    output = tmp_path / "inactive"
    execute(snapshot, registry, output, config, resume=False, stage="all")
    assert (output / "reports/final/index.html").exists()
    status = pd.read_parquet(output / "partitions/audit/coverage.parquet")
    assert status.status.tolist() == ["inactive"]


def test_conditional_day_effect_is_outside_main_comparison(workspace, tmp_path):
    import yaml

    snapshot, registry, config = workspace
    raw = yaml.safe_load(config.read_text())
    raw["validation"]["variants"] = ["m3", "m3_known_day"]
    config.write_text(yaml.safe_dump(raw))
    output = tmp_path / "run"
    execute(snapshot, registry, output, config, resume=False, stage="compare")
    main = pd.read_parquet(output / "partitions/compare/metrics.parquet")
    diagnostic = pd.read_parquet(output / "partitions/conditional/metrics.parquet")
    assert main.variant.unique().tolist() == ["m3"]
    assert diagnostic.variant.unique().tolist() == ["m3_known_day"]
    assert diagnostic.conditional.all()
