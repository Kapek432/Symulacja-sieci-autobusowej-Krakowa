"""CLI przetwarzania pozwala odizolować nową serię danych od starszych wyników."""

import sys
from pathlib import Path

import yaml

from krakbus.config import DEFAULT_CONFIG
from krakbus.observed import pipeline


def test_cli_uses_explicit_config_without_touching_default_output(
    tmp_path, monkeypatch
):
    source = yaml.safe_load(DEFAULT_CONFIG.read_text())
    source["data"]["raw_dir"] = str(tmp_path / "raw")
    source["data"]["processed_dir"] = str(tmp_path / "final-observations")
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump(source))
    called = []
    monkeypatch.setattr(
        pipeline, "run", lambda cfg, **kwargs: called.append((cfg, kwargs))
    )
    monkeypatch.setattr(
        sys,
        "argv",
        ["build-events", "--config", str(config), "--dry-run", "--days", "2026-11-14"],
    )
    pipeline.main()
    assert len(called) == 1
    cfg, kwargs = called[0]
    assert cfg.data.processed_dir == tmp_path / "final-observations"
    assert cfg.data.raw_dir == tmp_path / "raw"
    assert kwargs == {"full": False, "force": {"2026-11-14"}, "dry_run": True}
    assert not cfg.data.processed_dir.exists()
    assert (
        Path(source["data"]["processed_dir"])
        != pipeline.load_config().data.processed_dir
    )


def test_quality_config_can_disable_legacy_day_roles(tmp_path):
    from krakbus.config import load_config
    from krakbus.observed.days import load_split

    raw = yaml.safe_load(DEFAULT_CONFIG.read_text())
    raw["days"]["split_file"] = None
    path = tmp_path / "config.yaml"
    path.write_text(yaml.safe_dump(raw))
    cfg = load_config(path)
    assert cfg.days.split_file is None
    assert load_split(cfg.days.split_file) == {}
