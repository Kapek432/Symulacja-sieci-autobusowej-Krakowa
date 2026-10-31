from dataclasses import replace

import pytest

from tests.sim.operational_fixtures import operational_net


def policy(cap=60.0, **kw):
    from krakbus.sim.holding import HoldingPolicy, HoldPoint

    return HoldingPolicy((HoldPoint("A", "0", "s1"),), cap, **kw)


def test_first_trip_and_schedule_ties_skipped():
    from krakbus.sim.holding import prepare_holding

    table = prepare_holding(
        operational_net(starts=(18000, 18600, 18600, 19200)), policy()
    )
    assert (
        table.loc[table.trip_id.eq("T0"), "reason"].iloc[0]
        == "no_scheduled_predecessor"
    )
    assert set(table.loc[table.trip_id.isin(["T1", "T2"]), "reason"]) == {
        "schedule_tie"
    }
    assert table.loc[table.trip_id.eq("T3"), "target_headway_s"].iloc[0] == 600.0


def test_repeated_control_visit_refused():
    from krakbus.sim.holding import prepare_holding

    with pytest.raises(ValueError, match="wielokrotn|powt"):
        prepare_holding(
            operational_net(offsets=(0, 60, 120, 180), stops=["s0", "s1", "s1", "s2"]),
            policy(),
        )


def test_window_and_direction_mask():
    from krakbus.sim.holding import prepare_holding

    table = prepare_holding(operational_net(), policy(end_s=18660))
    assert not table.eligible.any()
    net = operational_net()
    trips = net.trips.copy()
    trips.loc["T1", "direction_id"] = "1"
    table = prepare_holding(replace(net, trips=trips), policy())
    assert set(table.trip_id) == {"T0"}
