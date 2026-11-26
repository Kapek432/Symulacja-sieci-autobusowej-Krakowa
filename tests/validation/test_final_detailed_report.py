"""Zliczenie zwycięstw oddziela remisy, małą próbę i brak wariantu."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest


def module():
    path = (
        Path(__file__).resolve().parents[2] / "tools/reports/publish_final_detailed.py"
    )
    spec = importlib.util.spec_from_file_location("publish_detailed", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_winners_keep_numerical_ties_and_low_support_explicit():
    tool = module()
    rows = []
    for route, values, n, days in [
        ("A", [10, 10 + 1e-7, 20], 300, 3),
        ("B", [9, 10, 20], 10, 1),
        ("C", [20, 10, 9], 300, 3),
    ]:
        for variant, value in zip(["m3", "ar", "schedule"], values, strict=True):
            rows.append(
                {
                    "route_id": route,
                    "variant": variant,
                    "rmse_s": value,
                    "n": n,
                    "n_days": days,
                }
            )
    result, counts = tool.rank_lines(pd.DataFrame(rows), ["m3", "ar", "schedule"])
    assert result.set_index("route_id").loc["A", "n_tied_best"] == 2
    assert not result.set_index("route_id").loc["B", "qualified_support"]
    assert result.set_index("route_id").loc["C", "winning_variants"] == "schedule"
    qualified = counts.loc[counts.support_scope.eq("qualified")].set_index("variant")
    assert qualified.loc["ar", "n_tied_wins"] == 1
    assert qualified.loc["m3", "n_sole_wins"] == 0
    assert qualified.loc["schedule", "n_sole_wins"] == 1


def test_ranking_refuses_different_event_support_between_variants():
    tool = module()
    frame = pd.DataFrame(
        {
            "route_id": ["A", "A"],
            "variant": ["m3", "schedule"],
            "rmse_s": [1, 2],
            "n": [100, 99],
            "n_days": [3, 3],
        }
    )
    with pytest.raises(ValueError, match="wsparci"):
        tool.rank_lines(frame, ["m3", "schedule"])


def test_publication_keeps_no_gps_lines_and_rejects_incomplete_run(
    tmp_path, monkeypatch
):
    import json

    import numpy as np

    from krakbus.calib.snapshot import sha256
    from krakbus.validation.artifacts import write_partition
    from tests.validation.test_final_detailed import module as load_runner

    tool = module()
    producer = load_runner()
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    (tmp_path / "docs/results").mkdir(parents=True)
    source, reference = tmp_path / "run", tmp_path / "comparison-test"
    source.mkdir()
    reference.mkdir()
    days = {
        f"2026-11-{d:02}": "special_test" if d in [10, 11, 12] else "test"
        for d in [7, 8, 9, 10, 11, 12, 13, 14]
    }
    seeds = list(range(60101, 60131))
    (reference / "run.json").write_text(
        json.dumps({"identity": {"days": days, "seeds": seeds}})
    )
    (source / "run.json").write_text(
        json.dumps(
            {
                "identity": {
                    "days": days,
                    "seeds": seeds,
                    "reference_run_sha256": sha256(reference / "run.json"),
                }
            }
        )
    )
    with pytest.raises(ValueError, match="brak doby"):
        tool.publish(source)
    meta = pd.DataFrame(
        {
            "route_id": ["A", "A", "B"],
            "direction_id": ["0", "0", "1"],
            "hour": [8, 8, 9],
            "position": [0.0, 0.5, 1.0],
        }
    )
    for day, cohort in days.items():
        frames = []
        quality = []
        for v in tool.VARIANTS:
            score = producer.strata_scores(meta, np.array([1.0, 2.0, 3.0])).assign(
                variant=v, day=day, cohort=cohort
            )
            frames.append(score)
            for scope in tool.SCOPES:
                quality.append(
                    score.loc[score.kind.eq("all")].assign(quality_scope=scope)
                )
        write_partition(
            source,
            day,
            {
                "strata.parquet": pd.concat(frames, ignore_index=True),
                "quality.parquet": pd.concat(quality, ignore_index=True),
                "reproduction.parquet": pd.DataFrame(
                    {
                        "variant": tool.VARIANTS,
                        "max_error_s": [0.0] * 6,
                        "n_arrivals": [3] * 6,
                    }
                ),
            },
        )
        folder = reference / "partitions" / day
        folder.mkdir(parents=True)
        pd.DataFrame({"route_id": ["A", "B", "C"], "n_gps": [2, 1, 0]}).to_parquet(
            folder / "coverage.parquet", index=False
        )
    tool.publish(source)
    out = tmp_path / "docs/benchmarks/final-v1"
    ranks = pd.read_csv(out / "detailed-line-ranks.csv")
    assert ranks.set_index("route_id").loc["C", "status"] == "no_evaluable_gps"
    proof = json.loads((out / "detailed-sources.json").read_text())
    assert all(
        sha256(tmp_path / name) == digest for name, digest in proof["files"].items()
    )
