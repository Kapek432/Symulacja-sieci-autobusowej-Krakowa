import numpy as np
import pandas as pd

from krakbus.scenarios.protocol import ImpactSettings, SegmentShock, Variant
from krakbus.scenarios.shock_metrics import recovery, score_impact_pair


def test_recovery_requires_three_observed_quiet_bins():
    profile = pd.DataFrame(
        {
            "bin_start_s": [27000, 27900, 28800, 29700],
            "mean_extra_s": [40, 5, 0, 0],
            "n": [12] * 4,
        }
    )
    out = recovery(profile, 27000, 30600, ImpactSettings(), min_n=10)
    assert out["time_s"] == 900
    assert out["censored"] == 0
    profile.loc[2, "n"] = 0
    out = recovery(profile, 27000, 30600, ImpactSettings(), min_n=10)
    assert np.isnan(out["time_s"])
    assert out["restricted_s"] == 3600
    assert out["censored"] == 1


def test_direct_indirect_and_unrelated_courses_are_distinct(workspace):
    from dataclasses import replace

    from tests.scenarios.test_inputs import protocol

    shock = SegmentShock("s", "t", 25200, 27000, 120)
    p = replace(
        protocol(workspace),
        routes=("A", "B", "C"),
        variants=(Variant("baseline"), Variant("shock", shocks=(shock,))),
    )
    plan = pd.DataFrame(
        {
            "service_date": ["2026-10-14"] * 6,
            "trip_id": ["a", "a", "b", "b", "c", "c"],
            "stop_sequence": [1, 2] * 3,
            "route_id": ["A", "A", "B", "B", "C", "C"],
            "prev_trip": [None, None, "a", "a", None, None],
            "stop_id": ["s", "t", "u", "v", "u", "v"],
            "to_stop": ["t", None, "v", None, "v", None],
            "arr_s": [25500, 25800, 27900, 28200, 27900, 28200],
            "dep_s": [25500, 25800, 27900, 28200, 27900, 28200],
        }
    )
    base = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=0.0, dep_delay_s=0.0, replication=0, variant="baseline"
    )
    changed = base.assign(
        variant="shock",
        arr_delay_s=[0, 120, 60, 60, 0, 0],
        dep_delay_s=[0, 120, 60, 60, 0, 0],
    )
    result, profiles = score_impact_pair(pd.concat([base, changed]), plan, p)

    def value(metric, route="__network__", other=""):
        return result.loc[
            result.variant.eq("shock")
            & result.route_id.eq(route)
            & result.other_route.eq(other)
            & result.metric.eq(metric),
            "value",
        ].iloc[0]

    assert value("affected_courses") == 2
    assert value("affected_lines") == 2
    assert value("direct_affected_courses") == 1
    assert value("indirect_affected_courses") == 1
    assert value("other_affected_courses") == 0
    assert value("affected_fraction") == 2 / 3
    assert value("block_spread_courses", "A", "B") == 1
    assert value("block_spread_courses", "A", "C") == 0
    assert set(profiles.variant) == {"baseline", "shock"}


def test_recovery_is_not_declared_before_later_rebound():
    profile = pd.DataFrame(
        {
            "bin_start_s": np.arange(27000, 34200, 900),
            "mean_extra_s": [40, 0, 0, 0, 20, 0, 0, 0],
            "n": [12] * 8,
        }
    )
    out = recovery(profile, 27000, 34200, ImpactSettings(), min_n=10)
    assert out["time_s"] == 4500
