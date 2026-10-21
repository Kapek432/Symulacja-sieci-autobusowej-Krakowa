from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from krakbus.scenarios.interventions import apply_variant, simulate_pair
from krakbus.scenarios.protocol import ScenarioProtocol, Variant
from krakbus.sim.params import LoopParams, SimConfig
from tests.sim.conftest import DATE, zero_model


def test_reserve_identity_and_no_mutation(small_net):
    cfg = SimConfig({}, zero_model(), "observed", 0)
    original = small_net.trips.copy(deep=True)
    net, _, diag = apply_variant(small_net, cfg, Variant("half", 0.5), ("A",))
    assert net.trips.loc["A1", "layover_in_s"] == 150
    assert net.trips.loc["A2", "layover_in_s"] == 150
    pd.testing.assert_frame_equal(original, small_net.trips)
    identity, _, _ = apply_variant(small_net, cfg, Variant("same"), ("A",))
    pd.testing.assert_frame_equal(identity.trips, original)
    assert diag.changed.sum() == 2
    bad = original.copy()
    bad.loc["A1", "layover_in_s"] = -10
    changed, _, _ = apply_variant(
        replace(small_net, trips=bad), cfg, Variant("half", 0.5), ("A",)
    )
    assert changed.trips.loc["A1", "layover_in_s"] == -10


class Bank:
    def draw(self, net, routes, seed):
        return pd.Series({"B1": 120.0})


def test_boundary_reserve_pair_and_shared_noise(small_net, tmp_path):
    trips = small_net.trips.copy()
    trips.loc["A2", "layover_in_s"] = 100
    net = replace(small_net, trips=trips)
    model = zero_model(loop=LoopParams(60, 0, 0))
    inputs = SimpleNamespace(
        networks={DATE: net}, cfg=SimConfig({}, model, "observed", 0), boundary=Bank()
    )
    p = ScenarioProtocol(
        "s1",
        tmp_path,
        tmp_path,
        "post_route_fit",
        ("A",),
        (DATE,),
        "fast",
        404,
        2,
        (Variant("baseline"), Variant("more", 1.5), Variant("same")),
        smoke=True,
    )
    result = simulate_pair(inputs, p, DATE, 0)
    first = lambda name: result[name].query("trip_id == 'A2'").iloc[0].dep_delay_s
    assert first("baseline") == 80
    assert first("more") == 30
    pd.testing.assert_frame_equal(
        result["baseline"].drop(columns=["variant", "run_id"]),
        result["same"].drop(columns=["variant", "run_id"]),
    )
    assert np.isfinite(result["more"].arr_delay_s).all()


def test_override_inherited_by_local_routes(small_net):
    cfg = SimConfig({}, zero_model(routes={"A": zero_model()}), "observed", 0)
    _, changed, _ = apply_variant(
        small_net, cfg, Variant("scale", overrides={"eta.scale_s": 7}), ("A",)
    )
    assert changed.model.eta.scale_s == 7
    assert changed.model.routes["A"].eta.scale_s == 7
    with pytest.raises(ValueError):
        apply_variant(
            small_net,
            cfg,
            Variant("bad", overrides={"drift_s_per_min.typo": 7}),
            ("A",),
        )
