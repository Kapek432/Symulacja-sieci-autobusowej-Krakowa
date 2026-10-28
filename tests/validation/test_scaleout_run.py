import json
from pathlib import Path

import pandas as pd
import pytest

from krakbus.calib.snapshot import create_snapshot, verify_snapshot
from krakbus.validation.queue import parse_route_jobs
from krakbus.validation.scaleout_run import (
    append_failures,
    failed_routes,
    freeze_worker,
    next_attempt,
    official_outcomes,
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
    (tmp_path / "result.json").write_text(
        json.dumps({"registry": "registries/batch-004"})
    )
    (tmp_path / "retry-001").mkdir()
    assert next_attempt(tmp_path) == ("retry-001", True)
    (tmp_path / "registries/retry-001").mkdir(parents=True)
    assert next_attempt(tmp_path) == ("retry-001", True)
    (tmp_path / "result.json").write_text(
        json.dumps({"registry": "registries/retry-001"})
    )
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


class FakeRun:
    """Środowisko `run()` bez symulacji: partie tworzą raporty od razu.

    Attributes:
        crash: Linie, których partia kończy się kodem 137 bez raportu.
        fail: Linie z wynikiem `failed` w raporcie partii.
    """

    def __init__(self, tmp_path, monkeypatch, corridor=("C",)):
        import yaml

        from krakbus.validation import scaleout_run as module

        self.module = module
        self.crash, self.fail = set(), set()
        self.published, self.commands = [], []
        self.worker = tmp_path / "worker"
        (self.worker / "configs/calib").mkdir(parents=True)
        raw = yaml.safe_load(Path("configs/config.yaml").read_text())
        raw["validation"]["coverage_target"] = 0.5
        raw["validation"]["routes"] = list(corridor)
        raw["validation"]["excluded_routes"] = ["X"]
        raw["calibration"]["corridor"]["routes"] = list(corridor)
        (self.worker / "configs/config.yaml").write_text(yaml.safe_dump(raw))
        (self.worker / "snapshot.json").write_text("{}")
        self.snapshot = create_snapshot(
            tmp_path, "snapshot", {"routes": ["C", "D", "X", "R1", "R2"]}, {}, {}
        )
        self.output = tmp_path / "run"
        training = pd.DataFrame(
            {
                "route_id": ["C"] * 2 + ["X"] + ["R1"] * 4 + ["R2"] * 3,
                "partition": "calib",
                "arr_delay_s": 0.0,
            }
        )
        monkeypatch.setattr(module, "training_frame", lambda s: training)
        monkeypatch.setattr(module, "freeze_worker", lambda root, out: self.worker)
        monkeypatch.setattr(module, "build_registry", self.registry)
        monkeypatch.setattr(module, "coverage", self.coverage)
        monkeypatch.setattr(module, "_launch_batch", self.launch)
        monkeypatch.setattr(module, "accepted_params", lambda registry: {})
        monkeypatch.setattr(module, "route_segments", lambda snapshot: {})
        monkeypatch.setattr(
            module,
            "choose_warm_start",
            lambda route, *a: {"values": {}, "source": {"kind": "corridor_median"}},
        )

    def registry(self, base, routes, output):
        accepted = (
            []
            if base.name == "calib"
            else list(verify_snapshot(base)["metadata"]["accepted_routes"])
        )
        accepted += [Path(p).parent.name.removeprefix("route-") for p in routes]
        self.published.append(output.name)
        return create_snapshot(
            output.parent, output.name, {"accepted_routes": accepted}, {}, {}
        )

    def coverage(self, training, registry, outcomes=None):
        accepted = verify_snapshot(registry)["metadata"]["accepted_routes"]
        counts = training.groupby("route_id").size()
        return pd.DataFrame(
            {
                "route_id": counts.index,
                "calibrated": counts.index.isin(accepted),
                "event_share": counts.to_numpy() / counts.sum(),
            }
        )

    def launch(self, command, worker_dir, log):
        self.commands.append(command)
        folder = Path(command[command.index("--output") + 1])
        routes = command[command.index("--routes") + 1 : command.index("--output")]
        folder.mkdir(parents=True, exist_ok=True)
        if set(routes) & self.crash:
            return FakeHandle(1, 137)
        results = [
            {"route_id": r, "status": "failed" if r in self.fail else "ok"}
            for r in routes
        ]
        create_snapshot(folder, "report", {"results": results}, {}, {})
        return FakeHandle(1)

    def run(self, **kwargs):
        return self.module.run(self.snapshot, self.output, **kwargs)

    def result(self):
        return json.loads((self.output / "result.json").read_text())

    def routes_of(self, command):
        return command[command.index("--routes") + 1 : command.index("--output")]


def test_run_publishes_in_order_and_stops_at_target(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch)
    env.run(route_jobs=2)
    assert env.published[0] == "initial"
    assert [env.routes_of(c) for c in env.commands][:2] == [["C"], ["X"]]
    result = env.result()
    # C 0,2 + X 0,1 + R1 0,4 = 0,7 >= 0,5 po partii 4; R2 nie jest publikowana.
    assert result["coverage"] == pytest.approx(0.7)
    assert result["complete"] is True
    assert "R2" not in result["accepted_routes"]
    assert env.published[1:] == ["batch-002", "batch-003", "batch-004"]
    outcomes = pd.read_csv(env.output / "outcomes.csv")
    assert set(outcomes.route_jobs) == {2}


def test_retry_runs_each_failed_line_of_one_batch_separately(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch, corridor=("C", "D"))
    env.fail = {"C", "D"}
    env.run(route_jobs=1)
    env.fail = set()
    env.commands.clear()
    env.run(resume=True, retry_failed=True, route_jobs=1)
    outputs = [c[c.index("--output") + 1] for c in env.commands]
    assert [env.routes_of(c) for c in env.commands] == [["C"], ["D"]]
    assert len(set(outputs)) == 2
    assert env.published[-1] == "retry-001"
    registry = verify_snapshot(env.output / "registries/retry-001")
    assert {"C", "D"} <= set(registry["metadata"]["accepted_routes"])
    assert env.result()["registry"].endswith("registries/retry-001")


def test_unpublished_failures_do_not_drive_retry():
    outcomes = pd.DataFrame(
        {
            "route_id": ["A", "B", "C"],
            "status": ["failed", "failed", "crashed"],
            "published": [True, False, False],
        }
    )
    assert failed_routes(outcomes) == ["A"]
    assert official_outcomes(outcomes).route_id.tolist() == ["A", "C"]
    legacy = outcomes.drop(columns="published")
    assert failed_routes(legacy) == ["A", "B"]


def test_crash_marks_run_incomplete_and_blocks_retry(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch)
    env.crash = {"X"}
    env.run(route_jobs=1)
    result = env.result()
    assert result["complete"] is False and result["blocked_batch"] == 3
    with pytest.raises(ValueError, match="ukończonej"):
        env.run(resume=True, retry_failed=True)
    env.crash = set()
    env.run(resume=True)
    assert env.result()["complete"] is True


def test_plain_resume_after_retry_is_refused(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch)
    env.fail = {"C"}
    env.run()
    env.fail = set()
    env.run(resume=True, retry_failed=True)
    with pytest.raises(ValueError, match="retry"):
        env.run(resume=True)


def test_invalid_route_jobs_refused_before_any_side_effect(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch)
    for bad in ("0", "-1", "abc"):
        with pytest.raises(ValueError, match="route_jobs"):
            env.run(route_jobs=bad)
    assert not env.output.exists()
    assert parse_route_jobs("auto") == "auto" and parse_route_jobs("4") == 4


def test_failed_warm_start_preparation_leaves_no_retry_folder(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch)
    env.fail = {"C"}
    env.run()

    def broken(snapshot):
        raise RuntimeError("uszkodzona sieć")

    monkeypatch.setattr(env.module, "route_segments", broken)
    with pytest.raises(RuntimeError):
        env.run(resume=True, retry_failed=True)
    assert not (env.output / "retry-001").exists()


def test_retry_crash_sets_exit_failure_and_resumes_same_attempt(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch, corridor=("C", "D"))
    env.fail = {"C", "D"}
    env.run(route_jobs=1)
    base_registry = env.result()["registry"]
    env.fail = set()
    env.crash = {"D"}
    monkeypatch.setattr(
        "sys.argv",
        [
            "scaleout_run",
            "--snapshot",
            str(env.snapshot),
            "--output",
            str(env.output),
            "--resume",
            "--retry-failed",
            "--route-jobs",
            "1",
        ],
    )
    with pytest.raises(SystemExit) as exc:
        env.module.main()
    assert exc.value.code == 1
    assert env.result()["complete"] is False
    assert env.result()["registry"] == base_registry
    outcomes = pd.read_csv(env.output / "outcomes.csv")
    assert "crashed" in set(outcomes.status)

    env.crash = set()
    env.commands.clear()
    env.run(resume=True, retry_failed=True, route_jobs=2)
    assert [env.routes_of(c) for c in env.commands] == [["D"]]
    assert env.result()["complete"] is True
    assert env.result()["registry"].endswith("registries/retry-001")
    registry = verify_snapshot(env.output / "registries/retry-001")
    assert {"C", "D"} <= set(registry["metadata"]["accepted_routes"])


@pytest.mark.parametrize("boundary", ["registry", "progress", "result"])
def test_interrupted_retry_publication_recovers_without_refitting(
    tmp_path, monkeypatch, boundary
):
    env = FakeRun(tmp_path, monkeypatch)
    env.fail = {"C"}
    env.run(route_jobs=1)
    env.fail = set()
    originals = {
        "registry": env.module.build_registry,
        "progress": env.module._write_progress,
        "result": env.module._write_result,
    }
    names = {
        "registry": "build_registry",
        "progress": "_write_progress",
        "result": "_write_result",
    }

    def interrupted(*args, **kwargs):
        registry = args[2] if boundary != "result" else args[1]
        if registry.name == "retry-001":
            if boundary != "result":
                originals[boundary](*args, **kwargs)
            raise OSError("przerwany zapis publikacji")
        return originals[boundary](*args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(env.module, names[boundary], interrupted)
        with pytest.raises(OSError, match="przerwany zapis"):
            env.run(resume=True, retry_failed=True, route_jobs=1)
    env.commands.clear()
    env.run(resume=True, retry_failed=True, route_jobs=1)
    assert env.commands == []
    assert env.result()["complete"] is True
    assert env.result()["registry"].endswith("registries/retry-001")
    assert "C" in env.result()["accepted_routes"]
    outcomes = pd.read_csv(env.output / "outcomes.csv")
    assert len(outcomes.loc[outcomes.attempt.eq("retry-001")]) == 1
    assert not (env.output / "retry-002").exists()


@pytest.mark.parametrize("route_jobs", [1, 2, 4])
def test_speculative_crash_after_target_keeps_run_complete(
    tmp_path, monkeypatch, route_jobs
):
    env = FakeRun(tmp_path, monkeypatch)
    env.crash = {"R2"}
    env.run(route_jobs=route_jobs)
    result = env.result()
    assert result["complete"] is True
    assert result["blocked_batch"] is None
    assert result["coverage"] == pytest.approx(0.7)
    assert set(result["accepted_routes"]) == {"C", "X", "R1"}
    if route_jobs > 1:
        failures = [
            json.loads(row)
            for row in (env.output / "failures.jsonl").read_text().splitlines()
        ]
        assert any(r["route_id"] == "R2" and r["status"] == "crashed" for r in failures)


@pytest.mark.parametrize("filename", ["outcomes.csv", "coverage.csv", "result.json"])
def test_retry_checkpoint_replays_after_repeated_interrupted_file_replacement(
    tmp_path, monkeypatch, filename
):
    import os

    env = FakeRun(tmp_path, monkeypatch)
    env.fail = {"C"}
    env.run(route_jobs=1)
    env.fail = set()
    original = os.replace
    checkpoint = env.output / "retry-001/publication"

    def interrupted(source, target):
        if Path(target) == env.output / filename and checkpoint.exists():
            raise OSError("przerwana podmiana pliku")
        return original(source, target)

    with monkeypatch.context() as patch:
        patch.setattr(os, "replace", interrupted)
        for _ in range(2):
            with pytest.raises(OSError, match="przerwana podmiana"):
                env.run(resume=True, retry_failed=True, route_jobs=1)
            assert env.result()["complete"] is False
    env.commands.clear()
    env.run(resume=True, retry_failed=True, route_jobs=2)
    assert env.commands == []
    assert env.result()["complete"] is True
    assert "C" in env.result()["accepted_routes"]
    for name in ("outcomes.csv", "coverage.csv", "result.json"):
        assert (env.output / name).read_bytes() == (checkpoint / name).read_bytes()


def test_resume_repairs_legacy_csv_published_before_result(tmp_path, monkeypatch):
    env = FakeRun(tmp_path, monkeypatch)
    env.fail = {"C"}
    env.run(route_jobs=1)
    old_result = (env.output / "result.json").read_bytes()
    env.fail = set()
    original = env.module._write_result

    def interrupted(output, registry, *args, **kwargs):
        if registry.name == "retry-001":
            raise OSError("przerwany zapis")
        return original(output, registry, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(env.module, "_write_result", interrupted)
        with pytest.raises(OSError, match="przerwany zapis"):
            env.run(resume=True, retry_failed=True, route_jobs=1)
    # Stan starej wersji: CSV zawiera ok, JSON nadal wskazuje bazowy rejestr,
    # a katalog rejestru retry istnieje bez checkpointu publikacji.
    staging = next((env.output / "retry-001").glob("batch-*/report"))
    rows = pd.read_csv(env.output / "outcomes.csv").to_dict("records")
    rows.append(
        {
            "route_id": "C",
            "status": "ok",
            "batch": 2,
            "attempt": "retry-001",
            "published": True,
        }
    )
    pd.DataFrame(rows).to_csv(env.output / "outcomes.csv", index=False)
    (env.output / "result.json").write_bytes(old_result)
    assert staging.exists()
    env.commands.clear()
    env.run(resume=True, retry_failed=True, route_jobs=1)
    assert env.commands == []
    assert env.result()["complete"] is True
    assert env.result()["registry"].endswith("registries/retry-001")
    assert "C" in env.result()["accepted_routes"]
