from dataclasses import replace

import pandas as pd
import pytest

from krakbus.calib.empirical_boundary import EmpiricalBoundary, audit_training_boundary
from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network

from .conftest import DATE, TRIPS, TZ, make_schedule
from .test_calibration_api import context


def test_empirical_bank_excludes_holdout_outcomes_before_sampling(small_net):
    ctx, _, _ = context(small_net)
    ends = pd.Series({"A0": 10.0, "A1": 20.0, "A2": 30.0, "B0": 1e6, "B1": -1e6})
    ctx = replace(ctx, end_delays={DATE: ends})
    bank = EmpiricalBoundary.from_context(
        ctx, ["A"], ["B"], {"A": "frequent", "B": "regular"}
    )
    assert set(bank.table.route_id) == {"A"}
    assert bank.table.end_delay_s.tolist() == [10.0, 20.0, 30.0]
    sampled = bank.draw(small_net, ["A"], 123)
    assert sampled.index.tolist() == ["B1"]
    assert sampled.iloc[0] in [10.0, 20.0, 30.0]
    changed = replace(
        ctx,
        end_delays={
            DATE: ends
            * pd.Series({"A0": 1.0, "A1": 1.0, "A2": 1.0, "B0": 1000.0, "B1": 1000.0})
        },
    )
    other = EmpiricalBoundary.from_context(
        changed, ["A"], ["B"], {"A": "frequent", "B": "regular"}
    )
    pd.testing.assert_series_equal(sampled, other.draw(small_net, ["A"], 123))
    with pytest.raises(ValueError, match="walidacyj"):
        EmpiricalBoundary.from_context(ctx, ["A", "B"], ["B"], {})


def test_predecessor_draw_is_scope_independent_and_uses_only_past_training_bank(
    small_net,
):
    ctx, _, _ = context(small_net)
    ctx = replace(
        ctx, end_delays={DATE: pd.Series({"A0": 10.0, "A1": 20.0, "A2": 30.0})}
    )
    bank = EmpiricalBoundary.from_context(ctx, ["A"], [], {"A": "frequent"})
    extra = ("C0", "C", "0", "b2", [("x2", "06:20"), ("s3", "06:25")])
    net = build_network(index_schedule(make_schedule([*TRIPS, extra])), DATE, TZ)
    a = bank.draw(net, ["A"], 123)
    ac = bank.draw(net, ["A", "C"], 123)
    assert a.loc["B1"] == ac.loc["B1"]
    assert set(ac.index) == {"B0", "B1"}


def test_training_boundary_audit_rejects_observed_holdout_context(small_net):
    ctx, _, _ = context(small_net)
    ctx = replace(ctx, end_delays={DATE: pd.Series({"B1": 42.0})})
    with pytest.raises(ValueError, match="walidacyj"):
        audit_training_boundary(ctx, ["A"], ["B"])
    audit = audit_training_boundary(ctx, ["A"], ["X"])
    assert audit.loc[audit.prev_route.eq("B"), "observed"].all()
