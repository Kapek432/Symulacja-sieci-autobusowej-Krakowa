"""Publikacja współzmienności rozlicza brakujące seedy i zmienny skład par."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest


def module():
    path = Path(__file__).resolve().parents[2] / "tools/reports/publish_final_shared.py"
    spec = importlib.util.spec_from_file_location("publish_shared", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def rows():
    data = []
    for day in ["2026-11-07", "2026-11-08"]:
        for a, b in [("A", "B"), ("A", "C")]:
            for method in ["calib_centred", "within_segment"]:
                for variant, seed, value in [
                    ("gps", -1, 0.8),
                    ("m3", 1, 0.7),
                    ("m3", 2, 0.9),
                    ("no_u", 1, 0.0),
                    ("no_u", 2, 0.0),
                ]:
                    data.append(
                        {
                            "day": day,
                            "cohort": "test",
                            "route_a": a,
                            "route_b": b,
                            "method": method,
                            "variant": variant,
                            "seed": seed,
                            "correlation": value,
                            "covariance_s2": 10 * value,
                            "n_cells": 30,
                            "n_windows": 10,
                            "n_segments": 2,
                            "residual_df": 28,
                            "status": "ok",
                        }
                    )
    return pd.DataFrame(data)


def test_error_is_mean_absolute_error_of_each_replication_not_mean_correlation():
    tool = module()
    pairs = tool.pair_summary(rows(), [1, 2])
    assert np.allclose(pairs.error_m3, 0.1)
    assert np.allclose(pairs.error_no_u, 0.8)
    with pytest.raises(ValueError, match="siatka"):
        tool.pair_summary(rows().iloc[1:], [1, 2])


def test_incomplete_model_does_not_disappear_from_error_average():
    tool = module()
    frame = rows()
    frame.loc[
        (frame.variant == "m3") & (frame.seed == 1), ["correlation", "covariance_s2"]
    ] = np.nan
    frame.loc[(frame.variant == "m3") & (frame.seed == 1), "status"] = "constant"
    result = tool.pair_summary(frame, [1, 2])
    assert result.common_status.eq("model_unavailable").all()
    assert result.error_m3.isna().all()
    assert result.error_no_u.isna().all()


def test_balanced_support_requires_all_planned_days():
    tool = module()
    pairs = tool.pair_summary(rows(), [1, 2])
    pairs.loc[(pairs.day == "2026-11-08") & (pairs.route_b == "C"), "common_status"] = (
        "gps_unavailable"
    )
    daily = tool.daily_summary(pairs, ["2026-11-07", "2026-11-08"])
    available = daily.loc[daily.support == "available"]
    balanced = daily.loc[daily.support == "balanced"]
    assert set(available.n_pairs) == {1, 2}
    assert balanced.n_pairs.eq(1).all()


def test_full_publication_checks_artifacts_and_writes_uncertainty(
    tmp_path, monkeypatch
):
    import json

    from krakbus.calib.snapshot import sha256
    from krakbus.validation.artifacts import write_partition

    tool = module()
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
    pairs = pd.DataFrame({"route_a": ["A", "A"], "route_b": ["B", "C"]})
    write_partition(source, "calib-support", {"pairs.parquet": pairs})
    template = rows().loc[lambda d: d.day.eq("2026-11-07")]
    for day, cohort in days.items():
        values = [template.loc[template.variant.eq("gps")]]
        for seed in seeds:
            values.append(
                template.loc[~template.variant.eq("gps") & template.seed.eq(1)].assign(
                    seed=seed
                )
            )
        frame = pd.concat(values).assign(day=day, cohort=cohort)
        write_partition(
            source,
            day,
            {
                "scores.parquet": frame,
                "reproduction.parquet": pd.DataFrame(
                    {
                        "variant": ["m3", "no_u"],
                        "max_error_s": [0.0, 0.0],
                        "n_arrivals": [100, 100],
                    }
                ),
                "coverage.parquet": pd.DataFrame(
                    {
                        "n_segments_observed": [100],
                        "n_cells": [100],
                        "centre_fallback_n": [10],
                    }
                ),
            },
        )
    tool.publish(source)
    folder = tmp_path / "docs/benchmarks/final-v1"
    summary = pd.read_csv(folder / "shared-summary.csv")
    ordinary = summary.loc[summary.group.eq("ordinary")]
    assert ordinary.n_days.eq(5).all()
    assert ordinary.n_pairs_min.eq(2).all()
    assert np.allclose(ordinary.delta, -0.7)
    proof = json.loads((folder / "shared-sources.json").read_text())
    assert all(
        sha256(tmp_path / name) == digest for name, digest in proof["files"].items()
    )
    (source / "partitions/2026-11-07/scores.parquet").write_bytes(b"corrupted")
    with pytest.raises(ValueError):
        tool.publish(source)
