"""Opis rozkładu odróżnia średnią prognozę od mieszaniny losowych realizacji."""

import importlib.util
from pathlib import Path

import numpy as np
import pytest


def module(monkeypatch):
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/calibration/run_final_distributions.py"
    )
    monkeypatch.syspath_prepend(str(path.parent))
    spec = importlib.util.spec_from_file_location("final_distributions", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_distribution_thresholds_and_extreme_values_are_preserved(monkeypatch):
    tool = module(monkeypatch)
    values = np.array([-61.0, -1, 0, 300, 600, 100000])
    result = tool.describe(values)
    assert result["n_values"] == 6
    assert result["early_pct"] == pytest.approx(100 / 3)
    assert result["early_over1min_pct"] == pytest.approx(100 / 6)
    assert result["late_over5min_pct"] == pytest.approx(100 / 3)
    assert result["late_over10min_pct"] == pytest.approx(100 / 6)
    assert result["q99_delay_s"] > 90000
    with pytest.raises(ValueError, match="skończon"):
        tool.describe(np.array([0, np.nan]))


def test_mean_forecast_is_not_predictive_distribution(monkeypatch):
    tool = module(monkeypatch)
    forecasts = np.array([[-100.0, -100.0], [100.0, 100.0]])
    point = tool.describe(forecasts.mean(axis=0))
    predictive = tool.describe(forecasts.ravel())
    assert point["q90_abs_delay_s"] == 0
    assert predictive["q90_abs_delay_s"] == 100
    assert predictive["early_pct"] == 50


def test_reference_verification_handles_nullable_metrics(monkeypatch):
    import pandas as pd

    tool = module(monkeypatch)
    plain = pd.DataFrame({"n": [2], "mae_s": [1.0], "rmse_s": [2.0], "bias_s": [0.1]})
    nullable = plain.astype(
        {"n": "Int64", "mae_s": "Float64", "rmse_s": "Float64", "bias_s": "Float64"}
    )
    assert tool.verify_errors(plain, nullable) == 0
    with pytest.raises(AssertionError):
        tool.verify_errors(plain, nullable.assign(mae_s=1.1))


def publisher():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/reports/publish_final_distributions.py"
    )
    spec = importlib.util.spec_from_file_location("publish_distributions", path)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    return tool


def test_daily_summary_equal_weights_and_missing_line_support():
    import pandas as pd

    tool = publisher()
    frame = pd.DataFrame(
        [
            {
                "day": day,
                "cohort": "test",
                "route_id": route,
                "variant": "gps",
                "representation": "observed",
                "n_arrivals": n,
                **dict.fromkeys(tool.METRICS, value),
            }
            for day, route, n, value in [
                ("2026-11-09", "__all__", 100, 10),
                ("2026-11-13", "__all__", 1, 30),
                ("2026-11-13", "179", 1, 30),
            ]
        ]
    )
    summary = tool.summarize(frame).set_index(["group", "route_id"])
    assert summary.loc[("ordinary", "__all__"), "q99_abs_delay_s"] == 20
    assert summary.loc[("ordinary", "__all__"), "n_arrivals"] == 101
    assert summary.loc[("ordinary", "179"), "n_days"] == 1
    assert summary.loc[("ordinary", "179"), "q99_abs_delay_s"] == 30


def test_publication_rejects_missing_seeds_and_wrong_mixture_count(monkeypatch):
    import pandas as pd

    tool = publisher()
    scorer = module(monkeypatch)
    seeds = [1, 2]
    stats = scorer.describe([0.0])
    rows, reps = [], []
    for route in ["__all__", "179"]:
        rows.append(
            dict(
                route_id=route,
                variant="gps",
                representation="observed",
                n_arrivals=1,
                **stats,
            )
        )
        for variant in set(tool.LABELS) - {"gps"}:
            for representation in ["predictive", "mean_forecast"]:
                rows.append(
                    dict(
                        route_id=route,
                        variant=variant,
                        representation=representation,
                        n_arrivals=1,
                        **{
                            **stats,
                            "n_values": 2 if representation == "predictive" else 1,
                        },
                    )
                )
            for seed in seeds:
                reps.append(
                    dict(
                        route_id=route,
                        variant=variant,
                        replication=seed,
                        n_arrivals=1,
                        **stats,
                    )
                )
    frame, rep = pd.DataFrame(rows), pd.DataFrame(reps)
    tool.validate_tables(frame, rep, seeds)
    with pytest.raises(ValueError, match="replikacji"):
        tool.validate_tables(frame, rep.iloc[1:], seeds)
    frame.loc[frame.representation.eq("predictive"), "n_values"] = 1
    with pytest.raises(ValueError, match="mieszaniny"):
        tool.validate_tables(frame, rep, seeds)


def test_publication_rejects_incomplete_run(tmp_path):
    import json

    (tmp_path / "run.json").write_text(
        json.dumps({"identity": {"days": {"2026-11-07": "test"}, "seeds": [1]}})
    )
    with pytest.raises(ValueError, match="brak ukończonej doby"):
        publisher().publish(tmp_path)


def test_full_publication_preserves_predictive_and_mean_forecast(tmp_path, monkeypatch):
    import json

    import pandas as pd

    from krakbus.calib.snapshot import sha256
    from krakbus.validation.artifacts import write_partition

    tool = publisher()
    scorer = module(monkeypatch)
    monkeypatch.setattr(tool, "ROOT", tmp_path)
    (tmp_path / "docs/figures/final-v1").mkdir(parents=True)
    (tmp_path / "docs/results").mkdir(parents=True)
    source = tmp_path / "run"
    source.mkdir()
    reference = tmp_path / "comparison-test"
    reference.mkdir()
    days = {
        f"2026-11-{day:02}": "special_test" if day in [10, 11, 12] else "test"
        for day in [7, 8, 9, 10, 11, 12, 13, 14]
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
                    "variants": list(set(tool.LABELS) - {"gps"}),
                    "reference_run_sha256": sha256(reference / "run.json"),
                }
            }
        )
    )
    for day, cohort in days.items():
        rows, reps = [], []
        for route in ["__all__", "179"]:
            rows.append(
                dict(
                    route_id=route,
                    variant="gps",
                    representation="observed",
                    n_arrivals=1,
                    **scorer.describe([0]),
                )
            )
            for variant in set(tool.LABELS) - {"gps"}:
                for representation, values in [
                    ("mean_forecast", [0]),
                    ("predictive", [-100, 100] * 15),
                ]:
                    rows.append(
                        dict(
                            route_id=route,
                            variant=variant,
                            representation=representation,
                            n_arrivals=1,
                            **scorer.describe(values),
                        )
                    )
                for i, seed in enumerate(seeds):
                    reps.append(
                        dict(
                            route_id=route,
                            variant=variant,
                            replication=seed,
                            n_arrivals=1,
                            **scorer.describe([-100 if i % 2 == 0 else 100]),
                        )
                    )
        write_partition(
            source,
            day,
            {
                "distributions.parquet": pd.DataFrame(rows).assign(
                    day=day, cohort=cohort
                ),
                "replications.parquet": pd.DataFrame(reps).assign(
                    day=day, cohort=cohort
                ),
                "coverage.parquet": pd.DataFrame({"route_id": ["179"], "n_gps": [1]}),
                "reproduction.parquet": pd.DataFrame(
                    {
                        "max_error_s": [0.0],
                        "n_arrivals": [1],
                        "n_models": [6],
                        "n_seeds": [30],
                    }
                ),
            },
        )
    tool.publish(source)
    out = tmp_path / "docs/benchmarks/final-v1"
    summary = pd.read_csv(out / "distributions-wholecity.csv")
    full = summary.loc[
        summary.group.eq("ordinary") & summary.variant.eq("m3")
    ].set_index("representation")
    assert full.loc["predictive", "q90_abs_delay_s"] == 100
    assert full.loc["mean_forecast", "q90_abs_delay_s"] == 0
    assert full.n_days.eq(5).all()
    manifests = json.loads((out / "distributions-sources.json").read_text())
    assert all(
        sha256(tmp_path / name) == digest for name, digest in manifests["files"].items()
    )
