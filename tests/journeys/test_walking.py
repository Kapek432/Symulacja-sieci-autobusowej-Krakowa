import math

import pytest

from krakbus.journeys.models import WalkLink
from krakbus.journeys.walking import WalkingNetwork, load_limits


def test_directed_graph_limits_and_no_implicit_platform_connection():
    graph = WalkingNetwork(
        {"a", "b", "c", "up"}, [WalkLink("a", "b", 300), WalkLink("b", "c", 300)]
    )
    assert graph.distances("a", 600) == {"a": 0, "b": 300, "c": 600}
    assert "c" not in graph.distances("a", 599.9)
    assert graph.distances("c", 600) == {"c": 0}
    assert "up" not in graph.distances("a", 1000)


@pytest.mark.parametrize("distance", [-1, math.nan, math.inf])
def test_invalid_edges_are_rejected(distance):
    with pytest.raises(ValueError):
        WalkingNetwork({"a", "b"}, [WalkLink("a", "b", distance)])


def test_missing_node_and_invalid_limit_are_errors():
    with pytest.raises(ValueError):
        WalkingNetwork({"a"}, [WalkLink("a", "missing", 1)])
    graph = WalkingNetwork({"a"}, [])
    with pytest.raises(ValueError):
        graph.distances("missing", 600)
    with pytest.raises(ValueError):
        graph.distances("a", math.nan)


def test_zero_cycle_and_cheaper_indirect_path():
    graph = WalkingNetwork(
        {"a", "b", "c"},
        [
            WalkLink("a", "b", 0),
            WalkLink("b", "a", 0),
            WalkLink("a", "c", 50),
            WalkLink("b", "c", 5),
        ],
    )
    assert graph.distances("a", 100)["c"] == 5


def test_protocol_limits_are_loaded_from_project_configuration():
    limits = load_limits()
    assert limits.walking_speed_m_s == 1.3
    assert limits.access_limit_m == limits.egress_limit_m == 1000
    assert limits.transfer_limit_m == 600
    assert limits.total_walk_m == 2000
    assert limits.max_transfers == 2
    assert limits.horizon_s == 7200
    assert (limits.initial_buffer_s, limits.transfer_buffer_s) == (30, 60)


def test_invalid_model_limits_are_rejected():
    from dataclasses import replace

    limits = load_limits()
    with pytest.raises(ValueError):
        replace(limits, walking_speed_m_s=0)
    with pytest.raises(ValueError):
        replace(limits, max_transfers=1.5)
