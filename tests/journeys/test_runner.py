import json

import pandas as pd
import pytest
import yaml

from krakbus.journeys.inputs import freeze_inputs
from krakbus.journeys.runner import run_comparison
from tests.journeys.test_inputs import protocol


@pytest.mark.parametrize("walking_by_day", [False, True])
def test_paired_queries_paths_cost_and_resume_are_preserved(tmp_path, walking_by_day):
    file, config = protocol(tmp_path)
    if walking_by_day:
        config["walking"] = {config["days"][0]: config["walking"]}
        file.write_text(yaml.safe_dump(config))
    frozen = tmp_path / "frozen"
    freeze_inputs(file, frozen)
    out = tmp_path / "run"
    result = run_comparison(frozen, out)
    assert len(result["partitions"]) == 3
    frames = [pd.read_parquet(out / v["file"]) for v in result["partitions"].values()]
    assert len({tuple(f.query_id) for f in frames}) == 1
    new = next(f for f in frames if f.variant.iloc[0] == "new_line")
    assert new.iloc[0].total_s == 60
    assert new.iloc[0].walk_s + new.iloc[0].wait_s + new.iloc[0].ride_s == 60
    assert result["budgets"]["2026-10-08"]["budget_matched"]
    files = [out / v["file"] for v in result["partitions"].values()]
    before = [(f.read_bytes(), f.stat().st_mtime_ns) for f in files]
    run_comparison(frozen, out, resume=True)
    assert [(f.read_bytes(), f.stat().st_mtime_ns) for f in files] == before
    files[0].write_bytes(b"broken")
    with pytest.raises(ValueError):
        run_comparison(frozen, out, resume=True)


def test_existing_output_requires_explicit_resume(tmp_path):
    file, _ = protocol(tmp_path)
    frozen = tmp_path / "frozen"
    freeze_inputs(file, frozen)
    out = tmp_path / "run"
    run_comparison(frozen, out)
    with pytest.raises(ValueError):
        run_comparison(frozen, out)


def test_budget_mismatch_is_reported_without_retuning(tmp_path):
    from pathlib import Path

    file, p = protocol(tmp_path)
    path = Path(p["datasets"]["2026-10-08"]["strengthening"])
    data = json.loads(path.read_text())
    data["trips"][-1]["stops"][-1]["arrival_s"] += 60
    data["trips"][-1]["stops"][-1]["departure_s"] += 60
    path.write_text(json.dumps(data))
    before = path.read_bytes()
    frozen = tmp_path / "freeze"
    f = freeze_inputs(file, frozen)
    assert not f["budgets"]["2026-10-08"]["budget_matched"]
    assert f["budgets"]["2026-10-08"]["relative_mismatch"] == pytest.approx(2)
    run_comparison(frozen, tmp_path / "run")
    assert path.read_bytes() == before


def test_full_grid_is_paired_and_has_2592_queries():
    from krakbus.journeys.runner import query_grid

    relations = [
        {
            "id": f"{a}-{b}",
            "origin": a,
            "destination": b,
            "role": "main" if a == "campus" or b == "campus" else "control",
        }
        for x in ["campus", "przybyszewskiego", "plac"]
        for a, b in [(x, "arena"), ("arena", x)]
    ]
    p = {
        "days": ["2026-10-06", "2026-10-08", "2026-10-14"],
        "relations": relations,
        "window_s": [25200, 68400],
        "step_s": 300,
    }
    grid = query_grid(p)
    assert len(grid) == 2592 and len({r["query_id"] for r in grid}) == 2592
    assert sorted({r["clock_s"] for r in grid}) == list(range(25200, 68400, 300))
