import pytest

from krakbus.viz.msip import ancestor_frontier


def tree():
    return {
        0: {"index": 0},
        1: {"index": 1, "parentIndex": 0, "mesh": {}},
        2: {"index": 2, "parentIndex": 1, "mesh": {}},
        3: {"index": 3, "parentIndex": 1, "mesh": {}},
        4: {"index": 4, "parentIndex": 2, "mesh": {}},
        5: {"index": 5, "parentIndex": 3, "mesh": {}},
        6: {"index": 6, "parentIndex": 3, "mesh": {}},
    }


def test_frontier_covers_leaves_once_without_ancestor_overlap():
    nodes = tree()
    assert ancestor_frontier([4, 5, 6], nodes.__getitem__, 1) == {2, 3}
    assert ancestor_frontier([4, 5, 6], nodes.__getitem__, 2) == {1}
    assert ancestor_frontier([2, 4, 5], nodes.__getitem__, 0) == {2, 5}


def test_root_boundary_keeps_details_below_group_and_stops_at_meshless_root():
    nodes = tree()
    assert ancestor_frontier([5, 6], nodes.__getitem__, 99, root=3) == {3}
    assert ancestor_frontier([4, 5, 6], nodes.__getitem__, 99) == {1}


def test_invalid_steps_and_cycles_are_rejected():
    with pytest.raises(ValueError):
        ancestor_frontier([], tree().__getitem__, -1)
    nodes = tree()
    nodes[1]["parentIndex"] = 2
    with pytest.raises(ValueError, match="[Cc]ykl"):
        ancestor_frontier([4], nodes.__getitem__, 99)


def test_planar_radius_ignores_vertical_extent_and_normalizes_quaternion():
    from krakbus.viz.msip import obb_planar_radius

    assert obb_planar_radius([0, 0, 0], [10000, 3, 4], [0, 0, 0, 1]) == pytest.approx(5)
    assert obb_planar_radius([0, 0, 0], [10000, 3, 4], [0, 0, 0, 2]) == pytest.approx(5)
    with pytest.raises(ValueError):
        obb_planar_radius([0, 0, 0], [1, 2, 3], [0, 0, 0, 0])
