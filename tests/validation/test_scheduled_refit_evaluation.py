"""Ocena nowego refitu nie może przypadkiem użyć częściowego lub starego modelu."""

import importlib.util
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from tests.sim.conftest import zero_model
from tests.sim.operational_fixtures import operational_net


def tool():
    path = (
        Path(__file__).resolve().parents[2]
        / "tools/network_experiments/evaluate_scheduled_refit.py"
    )
    spec = importlib.util.spec_from_file_location("scheduled_refit_evaluation", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize("state", [None, "running", "needs_retry", "failed"])
def test_evaluation_refuses_unfinished_route_queue(tmp_path, state):
    module = tool()
    if state is not None:
        (tmp_path / "routes").mkdir()
        (tmp_path / "routes/result.json").write_text(json.dumps({"status": state}))
    with pytest.raises(ValueError, match="[Kk]alibrac"):
        module.final_registry(tmp_path)


def test_refit_variants_use_new_start_parameters_and_only_remove_shared_noise():
    module = tool()
    net = operational_net(starts=(25200, 25800), blocks=["b", "b"])
    model = zero_model(min_travel_s=1.0)
    model = replace(
        model,
        loop=replace(model.loop, delta_mean_s=30.0),
        u=replace(model.u, sigma_s=20.0),
    )
    predictions = dict(module.refit_delays(net, model, 7))
    assert set(predictions) == {"refit", "no_u"}
    np.testing.assert_array_equal(predictions["refit"][[0, 3]], [30.0, 30.0])
    np.testing.assert_allclose(predictions["no_u"], 30.0, atol=1e-6)
    assert not np.allclose(predictions["refit"], predictions["no_u"])


def test_refit_does_not_silently_upgrade_an_old_model():
    module = tool()
    net = operational_net(starts=(25200,))
    with pytest.raises(ValueError, match="reguł"):
        list(
            module.refit_delays(
                net, zero_model(min_travel_s=1.0, not_before_schedule=False), 7
            )
        )


def score_run(tmp_path):
    import pandas as pd

    from krakbus.validation.artifacts import open_run, write_partition

    module = tool()
    evaluation = {"held_out": {"2026-10-28": {}, "2026-10-29": {}}, "seeds": [1, 2]}
    output = tmp_path / "evaluation"
    open_run(output, {"test": True}, resume=False)
    for day, na, prediction in [("2026-10-28", 1, 4.0), ("2026-10-29", 9, 8.0)]:
        rows = []
        for variant in module.VARIANTS:
            seeds = [-1] if variant in ("gps", "schedule") else evaluation["seeds"]
            value = (
                0.0
                if variant == "gps"
                else (
                    10.0
                    if variant == "schedule"
                    else (5.0 if variant == "rule_only" else prediction)
                )
            )
            for seed in seeds:
                for route, n in [("A", na), ("B", 1), ("__city__", na + 1)]:
                    rows.append(
                        {
                            "day": day,
                            "variant": variant,
                            "seed": seed,
                            "route": route,
                            "n": n,
                            "mae_s": value,
                            "mse_s2": value**2,
                            "p90_s": value,
                        }
                    )
        write_partition(output, day, {"scores.parquet": pd.DataFrame(rows)})
    return module, output, evaluation


def test_summary_weights_arrivals_and_keeps_paired_differences(tmp_path):
    module, output, evaluation = score_run(tmp_path)
    result = module.summarize(output, evaluation)
    assert result["arrivals"] == 12
    assert result["route_count"] == 2
    assert result["models"]["refit"]["mae_s"] == pytest.approx(88.0 / 12)
    assert result["models"]["refit"]["delta_vs_schedule_mae_s"] == pytest.approx(
        88.0 / 12 - 10.0
    )
    assert result["models"]["refit"]["delta_vs_schedule_ci95_days_s"] == pytest.approx(
        [-6.0, -2.0]
    )


@pytest.mark.parametrize("missing", ["variant", "seed", "route"])
def test_summary_refuses_incomplete_comparisons(tmp_path, missing):
    import shutil

    import pandas as pd

    from krakbus.validation.artifacts import write_partition

    module, output, evaluation = score_run(tmp_path)
    day = "2026-10-28"
    part = output / "partitions" / day
    frame = pd.read_parquet(part / "scores.parquet")
    mask = frame.variant.eq("refit")
    if missing != "variant":
        mask &= frame.seed.eq(2)
    if missing == "route":
        mask &= frame.route.eq("A")
    shutil.rmtree(part)
    write_partition(output, day, {"scores.parquet": frame.loc[~mask]})
    with pytest.raises(ValueError, match="wariant|próby|ziarna"):
        module.summarize(output, evaluation)
