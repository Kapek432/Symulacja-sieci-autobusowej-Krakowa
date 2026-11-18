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
