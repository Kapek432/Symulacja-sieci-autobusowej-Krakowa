from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.protocol import ScenarioProtocol, Variant
from krakbus.scenarios.runner import protocol_record, run_experiment
from tests.scenarios.test_frozen_inputs import source
from tests.scenarios.test_inputs import protocol as legacy_protocol
from tests.sim.conftest import DATE


def operational_protocol(paths, family="holding"):
    from krakbus.scenarios.protocol import PriorityPolicy, PrioritySegment
    from krakbus.sim.holding import HoldingPolicy, HoldPoint

    variants = (
        (
            Variant("baseline"),
            Variant("hold0", holding=HoldingPolicy((HoldPoint("A", "0", "s2"),), 0.0)),
            Variant(
                "hold60", holding=HoldingPolicy((HoldPoint("A", "0", "s2"),), 60.0)
            ),
        )
        if family == "holding"
        else (
            Variant("baseline"),
            Variant(
                "eta1",
                priority=PriorityPolicy((PrioritySegment("A", "0", "s1", "s2"),), 1.0),
            ),
            Variant(
                "eta05",
                priority=PriorityPolicy((PrioritySegment("A", "0", "s1", "s2"),), 0.5),
            ),
        )
    )
    return ScenarioProtocol(
        "ops",
        paths[0],
        None,
        "frozen_file",
        ("A",),
        (DATE,),
        "operational",
        406,
        2,
        variants,
        smoke=True,
        frozen_model=source(paths),
    )


@pytest.mark.parametrize(
    "family,identity", [("holding", "hold0"), ("priority", "eta1")]
)
def test_operational_pair_crn_and_zero_controls(
    frozen_workspace, family, identity, tmp_path
):
    from krakbus.scenarios.interventions import simulate_pair_artifacts

    p = operational_protocol(frozen_workspace, family)
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    inputs = load_scenario_inputs(p, cfg)
    pair = simulate_pair_artifacts(inputs, p, DATE, 0)
    cols = ["trip_id", "stop_sequence", "arr_delay_s", "dep_delay_s"]
    pd.testing.assert_frame_equal(
        pair.events["baseline"][cols], pair.events[identity][cols]
    )
    again = simulate_pair_artifacts(inputs, p, DATE, 0)
    pd.testing.assert_frame_equal(pair.events[identity], again.events[identity])


def test_masks_models_and_plans_archived(frozen_workspace, tmp_path):
    p = operational_protocol(frozen_workspace)
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    run = tmp_path / "run"
    run_experiment(p, cfg, run)
    root = run / "partitions/inputs"
    assert (root / "model.yaml").is_file()
    assert (root / "targets" / f"{DATE}-holding.parquet").is_file()
    assert (root / "networks" / DATE / "trips.parquet").is_file()
    pair = run / f"partitions/pair-{DATE}-0000"
    assert (pair / "holding.parquet").is_file() and (
        pair / "chronology.parquet"
    ).is_file()
    paths = list(run.glob("partitions/pair-*/events.parquet"))
    times = [p.stat().st_mtime_ns for p in paths]
    run_experiment(p, cfg, run, resume=True)
    assert [p.stat().st_mtime_ns for p in paths] == times


def test_resume_rejects_changed_model_or_policy(frozen_workspace, tmp_path):
    p = operational_protocol(frozen_workspace)
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    run = tmp_path / "run"
    run_experiment(p, cfg, run)
    with pytest.raises(ValueError):
        run_experiment(replace(p, base_seed=999), cfg, run, resume=True)
    frozen_workspace[2].write_text(frozen_workspace[2].read_text() + "\n# changed\n")
    with pytest.raises(ValueError, match="SHA"):
        run_experiment(p, cfg, run, resume=True)


def test_valid_parquet_replacement_refused(frozen_workspace, tmp_path):
    p = operational_protocol(frozen_workspace)
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    run = tmp_path / "run"
    run_experiment(p, cfg, run)
    path = run / "partitions/inputs/plan.parquet"
    table = pd.read_parquet(path)
    table.loc[0, "arr_s"] += 1
    table.to_parquet(path, index=False)
    with pytest.raises(ValueError, match="SHA"):
        run_experiment(p, cfg, run, resume=True)


def test_legacy_protocol_record_unchanged(workspace):
    record = protocol_record(legacy_protocol(workspace))
    assert "frozen_model" not in record
    assert all("holding" not in v and "priority" not in v for v in record["variants"])


@pytest.mark.parametrize("changed", ["model", "config", "training", "evaluation"])
def test_source_changed_after_preparation_refused(
    frozen_workspace, tmp_path, monkeypatch, changed
):
    from krakbus.scenarios import runner

    p = operational_protocol(frozen_workspace)
    cfg = tmp_path / "config.yaml"
    cfg.write_text("{}")
    original = runner.open_run
    path = {
        "model": frozen_workspace[2],
        "config": cfg,
        "training": frozen_workspace[0] / "snapshot.json",
        "evaluation": frozen_workspace[1] / "snapshot.json",
    }[changed]

    def mutate(*args, **kwargs):
        result = original(*args, **kwargs)
        path.write_text(path.read_text() + " ")
        return result

    monkeypatch.setattr(runner, "open_run", mutate)
    with pytest.raises(ValueError, match="rewizja|SHA"):
        run_experiment(p, cfg, tmp_path / "run")
    assert not (tmp_path / "run/partitions/inputs").exists()
