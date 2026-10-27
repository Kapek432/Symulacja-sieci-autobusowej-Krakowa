import json
from pathlib import Path

import pandas as pd
import pytest

from krakbus.calib.snapshot import create_snapshot, verify_snapshot
from krakbus.validation.scaleout_run import (
    append_failures,
    failed_routes,
    freeze_worker,
    next_attempt,
    pending_batches,
    plan_retry,
    queue_batches,
    training_frame,
)
from krakbus.validation.scaleout_snapshot import prepare_scaleout_snapshot
from tests.validation.test_queue import FakeHandle


def test_batch_order_keeps_corridor_before_loo_and_ranking():
    batches = pending_batches(
        ["179", "124", "608"], ["123", "704"], ["124", "101", "123", "999"], {"179"}
    )
    assert batches == [["124", "608"], ["123", "704"], ["101"], ["999"]]


def test_training_ranking_reads_calib_support_without_legacy_audit(workspace, tmp_path):
    snapshot = prepare_scaleout_snapshot(workspace[0], tmp_path / "expanded")
    frame = training_frame(snapshot)
    assert set(frame.service_date) == {"2026-10-13"}
    assert set(frame.partition) == {"calib"}
    assert set(frame.route_id) == {"A", "B"}


def test_worker_resume_uses_archived_code_and_refuses_corruption(tmp_path):
    root = tmp_path / "root"
    (root / "src/pkg").mkdir(parents=True)
    (root / "configs").mkdir()
    (root / "data").mkdir()
    (root / "src/pkg/a.py").write_text("original")
    (root / "configs/config.yaml").write_text("budget: 64")
    worker = freeze_worker(root, tmp_path / "worker")
    (root / "src/pkg/a.py").write_text("new unrelated work")
    assert freeze_worker(root, worker) == worker
    assert (worker / "src/pkg/a.py").read_text() == "original"
    verify_snapshot(worker)
    (worker / "src/pkg/a.py").write_text("corrupt")
    with pytest.raises(ValueError, match="SHA"):
        freeze_worker(root, worker)


def test_failed_routes_uses_last_status():
    outcomes = pd.DataFrame(
        {
            "route_id": ["A", "B", "A", "C"],
            "status": ["failed", "low_n", "ok", "failed"],
        }
    )
    assert failed_routes(outcomes) == ["C"]


def test_append_failures_never_overwrites(tmp_path):
    path = tmp_path / "failures.jsonl"
    append_failures(path, [{"route_id": "A", "status": "crashed", "returncode": 137}])
    append_failures(path, [])
    append_failures(path, [{"route_id": "A", "status": "failed", "error": "x"}])
    lines = path.read_text().splitlines()
    assert [json.loads(line)["status"] for line in lines] == ["crashed", "failed"]


def test_next_attempt_resumes_unpublished_retry(tmp_path):
    assert next_attempt(tmp_path) == ("retry-001", False)
    (tmp_path / "retry-001").mkdir()
    assert next_attempt(tmp_path) == ("retry-001", True)
    (tmp_path / "registries/retry-001").mkdir(parents=True)
    assert next_attempt(tmp_path) == ("retry-002", False)


def fake_start(crash, started):
    """Start partii: tworzy raport albo kończy się awarią dla linii z `crash`."""

    def start(folder, routes, resume):
        started.append((folder.name, resume))
        folder.mkdir(parents=True, exist_ok=True)
        if set(routes) & crash:
            return FakeHandle(1, 137)
        create_snapshot(
            folder,
            "report",
            {"results": [{"route_id": r, "status": "ok"} for r in routes]},
            {},
            {},
        )
        return FakeHandle(1)

    return start


def test_crash_then_resume_keeps_diagnosis_and_order(tmp_path):
    jobs = [(n, tmp_path / f"batch-{n:03d}", [str(n)]) for n in (2, 3, 4)]
    failures = tmp_path / "failures.jsonl"
    accepted, started = [], []

    def accept(number, results, outcomes):
        accepted.append(number)
        return True

    first = queue_batches(
        jobs, 2, fake_start({"3"}, started), accept, failures, poll_s=0
    )
    assert accepted == [2]
    crashed = [r for r in first if r["status"] == "crashed"]
    assert [(r["route_id"], r["batch"], r["returncode"]) for r in crashed] == [
        ("3", 3, 137)
    ]
    assert crashed[0]["log"].endswith("batch-003.log")
    started.clear()
    second = queue_batches(
        jobs, 3, fake_start(set(), started), accept, failures, poll_s=0
    )
    assert started == [("batch-003", True)]
    assert accepted == [2, 2, 3, 4]
    assert [r["status"] for r in second] == ["ok", "ok", "ok"]
    assert all(r["published"] for r in second)
    lines = [json.loads(x) for x in failures.read_text().splitlines()]
    assert [(x["route_id"], x["status"]) for x in lines] == [("3", "crashed")]


def test_failed_lines_logged_once_per_run(tmp_path):
    jobs = [(2, tmp_path / "batch-002", ["A"])]
    failures = tmp_path / "failures.jsonl"

    def start(folder, routes, resume):
        create_snapshot(
            folder,
            "report",
            {"results": [{"route_id": "A", "status": "failed", "error": "x"}]},
            {},
            {},
        )
        return FakeHandle(1)

    def accept(number, results, outcomes):
        return True

    queue_batches(jobs, 1, start, accept, failures, poll_s=0)
    queue_batches(jobs, 1, start, accept, failures, poll_s=0)
    assert len(failures.read_text().splitlines()) == 1


def test_retry_records_missing_warm_start_as_failure():
    def choose(route):
        if route == "F":
            raise ValueError("brak sąsiada i linii korytarza do warm-startu linii F")
        return {"values": {"eta.scale_s": 1.0}, "source": {"kind": "neighbour"}}

    warm, rows = plan_retry(["F", "G"], choose, "retry-001")
    assert list(warm) == ["G"]
    assert rows == [
        {
            "route_id": "F",
            "status": "failed",
            "error_type": "ValueError",
            "error": "brak sąsiada i linii korytarza do warm-startu linii F",
            "attempt": "retry-001",
            "published": False,
        }
    ]


def test_run_publishes_in_order_and_stops_at_target(tmp_path, monkeypatch):
    import yaml

    from krakbus.validation import scaleout_run as module

    worker = tmp_path / "worker"
    (worker / "configs/calib").mkdir(parents=True)
    raw = yaml.safe_load(Path("configs/config.yaml").read_text())
    raw["validation"]["coverage_target"] = 0.5
    raw["validation"]["routes"] = ["C"]
    raw["validation"]["excluded_routes"] = ["X"]
    (worker / "configs/config.yaml").write_text(yaml.safe_dump(raw))
    (worker / "snapshot.json").write_text("{}")
    snapshot = tmp_path / "snapshot"
    create_snapshot(tmp_path, "snapshot", {"routes": ["C", "X", "R1", "R2"]}, {}, {})
    training = pd.DataFrame(
        {
            "route_id": ["C"] * 2 + ["X"] + ["R1"] * 4 + ["R2"] * 3,
            "partition": "calib",
            "arr_delay_s": 0.0,
        }
    )
    published = []

    def fake_registry(base, routes, output):
        accepted = (
            []
            if base.name == "calib"
            else list(verify_snapshot(base)["metadata"]["accepted_routes"])
        )
        accepted += [Path(p).parent.name.removeprefix("route-") for p in routes]
        published.append(output.name)
        return create_snapshot(
            output.parent, output.name, {"accepted_routes": accepted}, {}, {}
        )

    def fake_coverage(training, registry, outcomes=None):
        accepted = verify_snapshot(registry)["metadata"]["accepted_routes"]
        counts = training.groupby("route_id").size()
        return pd.DataFrame(
            {
                "route_id": counts.index,
                "calibrated": counts.index.isin(accepted),
                "event_share": counts.to_numpy() / counts.sum(),
            }
        )

    commands = []

    def fake_launch(command, worker_dir, log):
        commands.append(command)
        folder = Path(command[command.index("--output") + 1])
        routes = command[command.index("--routes") + 1 : command.index("--output")]
        folder.mkdir(parents=True, exist_ok=True)
        create_snapshot(
            folder,
            "report",
            {"results": [{"route_id": r, "status": "ok"} for r in routes]},
            {},
            {},
        )
        return FakeHandle(1)

    monkeypatch.setattr(module, "training_frame", lambda s: training)
    monkeypatch.setattr(module, "freeze_worker", lambda root, out: worker)
    monkeypatch.setattr(module, "build_registry", fake_registry)
    monkeypatch.setattr(module, "coverage", fake_coverage)
    monkeypatch.setattr(module, "_launch_batch", fake_launch)
    output = tmp_path / "run"
    module.run(snapshot, output, route_jobs=2)
    assert published[0] == "initial"
    assert published[1:] == sorted(published[1:])
    assert [c[c.index("--routes") + 1] for c in commands][:2] == ["C", "X"]
    result = json.loads((output / "result.json").read_text())
    # C 0,2 + X 0,1 + R1 0,4 = 0,7 >= 0,5 po partii 4; R2 nie jest publikowana.
    assert result["coverage"] == pytest.approx(0.7)
    assert "R2" not in result["accepted_routes"]
    assert published[1:] == ["batch-002", "batch-003", "batch-004"]
    outcomes = pd.read_csv(output / "outcomes.csv")
    assert set(outcomes.route_jobs) == {2}
