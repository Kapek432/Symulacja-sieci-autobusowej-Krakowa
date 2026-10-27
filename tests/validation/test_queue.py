import pytest

from krakbus.validation.queue import (
    available_memory_gib,
    resolve_route_jobs,
    run_ordered,
)


class FakeHandle:
    """Proces kończący się zadanym kodem po określonej liczbie odpytań."""

    def __init__(self, polls, code=0):
        self.polls = polls
        self.code = code
        self.terminated = False

    def poll(self):
        if self.terminated:
            return -15
        self.polls -= 1
        return self.code if self.polls <= 0 else None

    def terminate(self):
        self.terminated = True

    def wait(self, timeout=None):
        return -15 if self.terminated else self.code


def launcher(durations, codes=None, done=()):
    codes = codes or {}
    launched, handles = [], {}

    def launch(job):
        launched.append(job)
        if job in done:
            return None
        handles[job] = FakeHandle(durations[job], codes.get(job, 0))
        return handles[job]

    return launch, launched, handles


def recorder(stop_after=None):
    published = []

    def publish(job):
        published.append(job)
        return stop_after is None or job < stop_after

    return publish, published


def test_publish_order_is_independent_of_route_jobs_and_finish_order():
    for route_jobs in (1, 2, 4):
        launch, _, _ = launcher([5, 1, 4, 1, 2])
        publish, published = recorder()
        results = run_ordered(list(range(5)), route_jobs, launch, publish, poll_s=0)
        assert published == [0, 1, 2, 3, 4]
        assert [r.job for r in results] == [0, 1, 2, 3, 4]
        assert all(r.published and r.returncode == 0 for r in results)


def test_stop_after_target_does_not_publish_later_jobs():
    # Job 2 kończy się pierwszy i zwalnia miejsce dla 3; cel znany przed startem 4.
    launch, launched, _ = launcher([3, 3, 1, 9, 9])
    publish, published = recorder(stop_after=2)
    results = run_ordered(list(range(5)), 3, launch, publish, poll_s=0)
    assert published == [0, 1, 2]
    assert [r.job for r in results] == [0, 1, 2, 3]
    assert not results[3].published
    assert 4 not in launched


def test_crash_blocks_publication_but_other_jobs_still_run():
    launch, launched, _ = launcher([1, 2, 1, 1], codes={1: 137})
    publish, published = recorder()
    results = run_ordered(list(range(4)), 2, launch, publish, poll_s=0)
    assert published == [0]
    assert launched == [0, 1, 2, 3]
    assert [r.returncode for r in results] == [0, 137, 0, 0]
    assert not any(r.published for r in results[1:])


def test_already_finished_jobs_are_not_relaunched():
    launch, _, handles = launcher([1, 2, 1, 1], done={0, 2})
    publish, published = recorder()
    run_ordered(list(range(4)), 2, launch, publish, poll_s=0)
    assert published == [0, 1, 2, 3]
    assert sorted(handles) == [1, 3]


def test_interrupt_terminates_running_jobs():
    launch, _, handles = launcher([1, 50, 50])

    def publish(job):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run_ordered(list(range(3)), 3, launch, publish, poll_s=0)
    assert handles[1].terminated and handles[2].terminated


def auto(**kwargs):
    base = {
        "batch_workers": 3,
        "memory_per_job_gib": 2.0,
        "memory_fraction": 0.7,
        "cpus": 24,
        "memory_gib": 25.0,
    }
    return resolve_route_jobs("auto", **{**base, **kwargs})


def test_auto_uses_cpu_and_memory_limits():
    jobs, why = auto()
    assert (jobs, why["cpu_limit"], why["memory_limit"]) == (6, 6, 8)
    assert auto(memory_gib=5.0)[0] == 1
    jobs, why = auto(cpus=2, memory_gib=None)
    assert jobs == 1 and why["memory_limit"] is None


def test_route_jobs_rejects_invalid_values():
    kwargs = {
        "batch_workers": 3,
        "memory_per_job_gib": 2.0,
        "memory_fraction": 0.7,
        "cpus": 8,
        "memory_gib": 16.0,
    }
    for bad in (0, -1, "dwa", 1.5, True):
        with pytest.raises(ValueError, match="route_jobs"):
            resolve_route_jobs(bad, **kwargs)
    assert resolve_route_jobs(3, **kwargs)[0] == 3
    assert resolve_route_jobs("3", **kwargs)[0] == 3


def test_available_memory_reads_memavailable(tmp_path):
    (tmp_path / "meminfo").write_text(
        "MemTotal: 32000000 kB\nMemAvailable: 26214400 kB\n"
    )
    assert available_memory_gib(tmp_path / "meminfo") == pytest.approx(25.0)
    assert available_memory_gib(tmp_path / "missing") is None
