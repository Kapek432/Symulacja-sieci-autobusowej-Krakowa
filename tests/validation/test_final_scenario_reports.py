"""Publikacja odmawia niepełnej siatki końcowych scenariuszy."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest

from krakbus.validation.artifacts import open_run, write_partition


@pytest.mark.parametrize("kind", ["disruptions", "buffer_301", "reserve_bus"])
def test_report_requires_every_seed_and_variant(tmp_path, monkeypatch, kind):
    path = (
        Path(__file__).resolve().parents[2] / f"tools/reports/publish_final_{kind}.py"
    )
    spec = importlib.util.spec_from_file_location("final_scenario_report", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    source = tmp_path / "scenario"
    identity = {
        "days": ["2026-11-07"],
        "seeds": [60101],
        "buffers_min": [0, 2, 5, 8],
        "reaction_minutes": [2, 5, 10],
        "policies": ["control", "delay", "gap"],
        "doses_s": [120, 300, 600],
        "locations": [{"id": "P1"}],
    }
    open_run(source, identity, resume=False)
    with pytest.raises(ValueError, match="brak"):
        tool.publish(source)
    # Nawet ukończona partycja nie zastępuje pełnej siatki wariantów.
    frame = pd.DataFrame(
        {
            "day": identity["days"],
            "seed": identity["seeds"],
            "id": ["P1"],
            "dose_s": [120],
            "buffer_min": [0],
            "reaction_min": [2],
            "policy": ["control"],
        }
    )
    write_partition(source, "2026-11-07-s60101", {"pairs.parquet": frame})
    write_partition(source, "summary", {"pairs.parquet": frame})
    with pytest.raises(ValueError, match="siatka"):
        tool.publish(source)
