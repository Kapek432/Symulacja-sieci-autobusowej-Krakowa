import statistics
from pathlib import Path

import pytest
import yaml

from krakbus.calib.warm_start import (
    accepted_params,
    choose_warm_start,
    flat_params,
    route_segments,
)
from tests.validation.conftest import workspace  # noqa: F401


def params(scale):
    return {
        "drift_s_per_min": {"poza": 1.0, "szczyt_rano": 2.0, "szczyt_pop": 3.0},
        "eta": {"scale_s": scale, "df": 5.0},
        "loop": {"l_min_s": 60.0, "delta_mean_s": 10.0, "delta_sd_s": 20.0},
    }


def flat(scale):
    return flat_params(params(scale))


def test_flat_params_matches_fit_bounds():
    raw = yaml.safe_load(Path("configs/config.yaml").read_text())["calibration"]
    assert set(flat(10.0)) == set(raw["fit"]["bounds"])
    assert flat(10.0)["eta.scale_s"] == 10.0
    assert flat(10.0)["drift.szczyt_pop"] == 3.0


def test_neighbour_with_most_shared_segments_wins_ties_by_route_id():
    shared = {("a", "b"), ("b", "c"), ("c", "d")}
    segments = {"F": shared, "N1": shared, "N0": shared, "M": {("a", "b")}}
    accepted = {"N1": flat(1.0), "N0": flat(2.0), "M": flat(3.0)}
    ws = choose_warm_start("F", accepted, segments, ["M"], 3)
    assert ws["source"] == {"kind": "neighbour", "route": "N0", "shared_segments": 3}
    assert ws["values"] == flat(2.0)


def test_falls_back_to_corridor_median_below_threshold():
    segments = {"F": {("a", "b"), ("b", "c")}, "M": {("a", "b"), ("b", "c")}}
    accepted = {"C3": flat(30.0), "C1": flat(10.0), "C2": flat(50.0), "M": flat(1.0)}
    ws = choose_warm_start("F", accepted, segments, ["C1", "C2", "C3", "C9"], 3)
    assert ws["source"] == {"kind": "corridor_median", "routes": ["C1", "C2", "C3"]}
    assert ws["values"]["eta.scale_s"] == statistics.median([10.0, 30.0, 50.0])


def test_route_itself_is_never_its_neighbour():
    segments = {"F": {("a", "b"), ("b", "c"), ("c", "d")}}
    ws = choose_warm_start("F", {"F": flat(9.0), "C1": flat(4.0)}, segments, ["C1"], 3)
    assert ws["source"]["kind"] == "corridor_median"


def test_no_source_raises():
    with pytest.raises(ValueError, match="warm-startu"):
        choose_warm_start("F", {}, {"F": set()}, ["C1"], 3)


def test_route_segments_reads_calib_networks(workspace):  # noqa: F811
    segments = route_segments(workspace[0])
    assert set(segments) == {"A", "B"}
    assert all(segments[route] for route in segments)
    assert all(len(pair) == 2 for pair in segments["A"])


def test_accepted_params_reads_registry_routes(tmp_path):
    (tmp_path / "routes").mkdir()
    (tmp_path / "routes/7.yaml").write_text(
        yaml.safe_dump({"route_id": "7", "params": params(12.0)})
    )
    assert accepted_params(tmp_path) == {"7": flat(12.0)}
