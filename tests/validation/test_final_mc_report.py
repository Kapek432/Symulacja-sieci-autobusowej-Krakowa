"""Publikacja MC wymaga wszystkich checkpointów referencji, nie tylko końcowego statusu."""

import importlib.util
from pathlib import Path

import pytest

from krakbus.validation.artifacts import open_run


def test_mc_report_refuses_missing_day(tmp_path):
    path = Path(__file__).resolve().parents[2] / "tools/reports/publish_final_mc.py"
    spec = importlib.util.spec_from_file_location("final_mc_report", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    source = tmp_path / "run"
    open_run(source, {"days": ["2026-10-05"]}, resume=False)
    with pytest.raises(ValueError, match="brak"):
        tool.publish(source)
