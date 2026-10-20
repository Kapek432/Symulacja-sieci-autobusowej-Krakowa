import pandas as pd

from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.validation.blocks import score_pairs, select_pairs
from krakbus.validation.protocol import load_protocol
from tests.sim.conftest import TZ, make_schedule


def graph_network(shared=False, controls=True):
    trips = []
    for route, minute in [("A", "00"), ("B", "10"), ("C", "20"), ("D", "30")]:
        if not controls and route in ("C", "D"):
            continue
        prefix = "A" if route == "B" and shared else route
        for i, hour in enumerate(("06", "07")):
            block = "shared" if i == 0 and route in ("A", "B") else f"{route}{i}"
            end = str(int(minute) + 5).zfill(2)
            trips.append(
                (
                    f"{route}{i}",
                    route,
                    "0",
                    block,
                    [
                        (prefix + "1", f"{hour}:{minute}"),
                        (prefix + "2", f"{hour}:{end}"),
                    ],
                )
            )
    schedule = make_schedule(trips)
    schedule.calendar["date"] = "20261013"
    return build_network(index_schedule(schedule), "2026-10-13", TZ)


def test_shared_segment_pair_is_not_block_only(workspace):
    p = load_protocol(workspace[2])
    net = graph_network(shared=True)
    graph = select_pairs({net.service_date: net}, pd.DataFrame(), p)
    pair = graph.loc[graph.route_a.eq("A") & graph.route_b.eq("B")]
    assert pair.kind.tolist() == ["shared_and_block"]


def test_pair_selection_ignores_valid(workspace):
    p = load_protocol(workspace[2])
    net = graph_network()
    training = pd.DataFrame({"arr_delay_s": [0.0, 1.0]})
    first = select_pairs({net.service_date: net}, training, p)
    training["arr_delay_s"] = [1e6, -1e6]
    second = select_pairs({net.service_date: net}, training, p)
    pd.testing.assert_frame_equal(first, second)
    assert first.kind.eq("block_only").sum() == 1
    assert first.kind.eq("control").sum() == 5


def test_no_eligible_controls_has_status(workspace):
    p = load_protocol(workspace[2])
    net = graph_network(controls=False)
    graph = select_pairs({net.service_date: net}, pd.DataFrame(), p)
    assert graph.status.tolist() == ["no_eligible_controls"]


def test_window_alignment_is_day_local(workspace):
    p = load_protocol(workspace[2])
    pairs = pd.DataFrame(
        {
            "route_a": ["A"],
            "route_b": ["B"],
            "kind": ["block_only"],
            "reference_a": ["A"],
            "reference_b": ["B"],
            "status": ["ok"],
        }
    )
    plan = pd.DataFrame(
        {
            "service_date": ["d1", "d1", "d2", "d2"],
            "trip_id": ["a", "b", "a", "b"],
            "stop_sequence": [1] * 4,
            "route_id": ["A", "B", "A", "B"],
            "arr_s": [21600.0] * 4,
        }
    )
    events = plan[["service_date", "trip_id", "stop_sequence"]].assign(
        arr_delay_s=[10.0, 20.0, 30.0, 40.0]
    )
    result = score_pairs(pairs, plan, events, p)
    assert len(result) == 2
    assert result.n_windows.tolist() == [1, 1]
    assert result.correlation.isna().all()
