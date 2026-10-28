from dataclasses import replace
from pathlib import Path

import pytest

from krakbus.observed.events import index_schedule
from krakbus.sim.network import build_network
from krakbus.validation.profile import (
    city_once,
    compare_runs,
    hardware_info,
    summarize_runs,
)
from tests.sim.conftest import DATE, TRIPS, TZ, make_schedule


def fixture_network(date):
    net = build_network(index_schedule(make_schedule(TRIPS)), DATE, TZ)
    return replace(net, service_date=date)


def test_city_once_reports_counts_and_memory(workspace, tmp_path):
    out = city_once(
        DATE,
        "fast",
        1,
        workspace[1],
        network_loader=fixture_network,
        processed=tmp_path,
    )
    assert out["engine"] == "fast" and out["seed"] == 1
    assert out["n_trips"] > 0 and out["n_events"] > 0
    assert out["max_rss_mib"] > 0
    assert out["network_s"] >= 0 and out["engine_s"] >= 0


def test_profile_summary_takes_median_and_range():
    runs = [
        {"engine_s": 3.0, "engine": "fast"},
        {"engine_s": 1.0, "engine": "fast"},
        {"engine_s": 2.0, "engine": "fast"},
    ]
    assert summarize_runs(runs)["engine_s"] == {"median": 2.0, "min": 1.0, "max": 3.0}
    assert "engine" not in summarize_runs(runs)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_compare_runs_flags_differences(tmp_path):
    for jobs in ("jobs-1", "jobs-3"):
        write(tmp_path / jobs / "A/route-A/route.yaml", "same")
        write(tmp_path / jobs / "B/route-B/route.yaml", "same")
    write(tmp_path / "jobs-1/B/route-B/best.yaml", "one")
    write(tmp_path / "jobs-3/B/route-B/best.yaml", "two")
    result = compare_runs(tmp_path / "jobs-1", tmp_path / "jobs-3", ["A", "B"])
    assert result["identical"] is False
    assert result["differences"] == ["B/best.yaml"]
    same = compare_runs(tmp_path / "jobs-1", tmp_path / "jobs-1", ["A", "B"])
    assert same == {"identical": True, "differences": [], "compared": 3}


def test_compare_runs_treats_missing_artifact_as_difference(tmp_path):
    write(tmp_path / "jobs-1/A/route-A/route.yaml", "x")
    (tmp_path / "jobs-3/A/route-A").mkdir(parents=True)
    result = compare_runs(tmp_path / "jobs-1", tmp_path / "jobs-3", ["A"])
    assert result["differences"] == ["A/route.yaml"]


def test_hardware_info_names_machine():
    info = hardware_info()
    assert info["cpus"] >= 1
    assert info["memory_total_gib"] is None or info["memory_total_gib"] > 0
    assert {"python", "numpy", "pandas", "simpy", "optuna"} <= set(info["versions"])
    assert len(info["git_commit"]) == 40


@pytest.mark.parametrize("has_proc", [True, False])
def test_hardware_info_memory_with_and_without_proc(monkeypatch, has_proc):
    original = Path.read_text

    def read_text(path, *args, **kwargs):
        if str(path) in {"/proc/cpuinfo", "/proc/meminfo"}:
            if not has_proc:
                raise FileNotFoundError(path)
            return (
                "model name : test CPU\n"
                if path.name == "cpuinfo"
                else "MemTotal: 8388608 kB\n"
            )
        return original(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)
    info = hardware_info()
    assert info["memory_total_gib"] == (8.0 if has_proc else None)
