from dataclasses import replace

import pandas as pd
import pytest

from krakbus.scenarios.protocol import FrequencyChange
from tests.scenarios.test_frequency import frequency_net


def test_mixed_block_closure_before_removal():
    from krakbus.scenarios.frequency import change_timetable
    from krakbus.scenarios.frequency_blocks import rebuild_blocks

    net = frequency_net()
    trips = net.trips.copy()
    trips.loc["T0-4", "block_key"] = "mixed"
    trips.loc["T1-9", ["block_key", "route_id"]] = ["mixed", "B"]
    net = replace(net, trips=trips)
    change = FrequencyChange(("A",), "thin")
    target, _ = change_timetable(net, change)
    result, audit = rebuild_blocks(net, target, change, ("A", "B"))
    assert result.trips.loc["T1-9", "block_key"].startswith("s3-block-")
    assert "T1-9" in set(audit.trip_id)
    assert result.trips.loc["T1-9", "start_s"] == net.trips.loc["T1-9", "start_s"]


def test_missing_scope_rejected():
    from krakbus.scenarios.frequency_blocks import rebuild_blocks

    net = frequency_net()
    trips = net.trips.copy()
    trips.loc["T1-9", ["block_key", "route_id"]] = [trips.loc["T0-0", "block_key"], "B"]
    net = replace(net, trips=trips)
    with pytest.raises(ValueError, match="B"):
        rebuild_blocks(net, net, FrequencyChange(("A",), "control"), ("A",))


@pytest.mark.parametrize("gap,blocks", [(359, 2), (360, 1)])
def test_terminal_and_turnaround_constraints(gap, blocks):
    from krakbus.scenarios.frequency import reindex_network
    from krakbus.scenarios.frequency_blocks import rebuild_blocks

    net = frequency_net()
    trips = net.trips.loc[["T0-0", "T1-0"]].copy()
    trips.loc["T1-0", "start_s"] = trips.loc["T0-0", "end_s"] + gap
    trips.loc["T1-0", "end_s"] = trips.loc["T1-0", "start_s"] + 300
    net = reindex_network(net, trips, net.stop_times)
    result, _ = rebuild_blocks(net, net, FrequencyChange(("A",), "control"), ("A",))
    assert result.trips.block_key.nunique() == blocks
    # Same direction has disjoint terminal even when there is ample time.
    trips = frequency_net().trips.loc[["T0-0", "T0-2"]]
    net = reindex_network(frequency_net(), trips, frequency_net().stop_times)
    result, _ = rebuild_blocks(net, net, FrequencyChange(("A",), "control"), ("A",))
    assert result.trips.block_key.nunique() == 2


def test_untouched_blocks_and_deterministic_ties():
    from krakbus.scenarios.frequency_blocks import rebuild_blocks

    net = frequency_net()
    trips = net.trips.copy()
    trips.loc["T0-9", "route_id"] = "B"
    net = replace(net, trips=trips)
    result, _ = rebuild_blocks(net, net, FrequencyChange(("A",), "control"), ("A", "B"))
    again, _ = rebuild_blocks(net, net, FrequencyChange(("A",), "control"), ("A", "B"))
    pd.testing.assert_frame_equal(result.trips, again.trips)
    cols = ["block_key", "prev_trip", "layover_in_s", "start_s", "end_s"]
    pd.testing.assert_series_equal(
        net.trips.loc["T0-9", cols], result.trips.loc["T0-9", cols]
    )


def test_resources_use_actual_timetable():
    from krakbus.scenarios.frequency_blocks import resource_summary

    table = resource_summary(frequency_net(), ("A",)).set_index("scope")
    assert table.loc["A", "trips"] == 20
    assert table.loc["A", "in_service_s"] == 6000
    assert table.loc["A", "peak_in_service"] == 1
    assert table.loc["A", "blocks"] == 20
    assert table.loc["A", "headway_median_s"] == 1200
