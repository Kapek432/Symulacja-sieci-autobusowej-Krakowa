from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.inputs import load_scenario_inputs
from krakbus.scenarios.interventions import simulate_pair
from krakbus.scenarios.protocol import ScenarioProtocol, Variant
from tests.sim.conftest import DATE
from tests.validation.conftest import amended_snapshot


def protocol(workspace):
    snapshot, registry, _config = workspace
    return ScenarioProtocol(
        "s1",
        snapshot,
        registry,
        "temporal_route",
        ("A",),
        (DATE,),
        "fast",
        404,
        2,
        (Variant("baseline"), Variant("half", 0.5)),
        smoke=True,
    )


def test_inactive_route_refused(workspace):
    p = protocol(workspace)
    with pytest.raises(ValueError, match="aktyw"):
        load_scenario_inputs(replace(p, routes=("A", "Z")), workspace[2])


def test_evaluation_observations_never_drive_simulation(workspace, tmp_path):
    p = protocol(workspace)
    inputs = load_scenario_inputs(p, workspace[2])
    before = simulate_pair(inputs, p, DATE, 0)

    def change(name, table):
        if name == f"raw/events/{DATE}.parquet":
            table["arr_delay_s"] = 9999.0
            table["dep_delay_s"] = 9999.0
        return table

    other = amended_snapshot(p.snapshot, tmp_path / "changed", change_table=change)
    other_p = replace(p, snapshot=other)
    after = simulate_pair(load_scenario_inputs(other_p, workspace[2]), other_p, DATE, 0)
    for variant in before:
        pd.testing.assert_frame_equal(before[variant], after[variant])
