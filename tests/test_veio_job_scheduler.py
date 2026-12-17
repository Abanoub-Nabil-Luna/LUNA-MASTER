# -*- coding: utf-8 -*-
"""اختبارات مجدول المهام الخلفية — offscreen بالكامل بزمن مثبت."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_job_scheduler.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_job_scheduler", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


NOW = 1_766_000_000.0


def test_parse_schedule_every(mod):
    spec = mod.parse_schedule("every:120")
    assert spec.kind == "every" and spec.interval_seconds == 120
    assert spec.first_due(NOW) == NOW + 120


def test_parse_schedule_hourly_and_daily(mod):
    hourly = mod.parse_schedule("hourly:15")
    due = hourly.first_due(NOW)
    assert due > NOW and int(due) % 3600 == 15 * 60
    daily = mod.parse_schedule("daily:03:30")
    due2 = daily.first_due(NOW)
    assert due2 > NOW and int(due2) % 86400 == 3 * 3600 + 30 * 60


def test_parse_schedule_rejects_garbage(mod):
    for bad in ["", "ليس جدولًا", "every:0", "every:-5", "hourly:99", "daily:25:00",
                "daily:3:5x", "weekly:1", "every:", "daily:3"]:
        with pytest.raises(mod.ScheduleError):
            mod.parse_schedule(bad)


def test_next_backoff_exponential_with_cap(mod):
    assert mod.next_backoff(1) == 2.0
    assert mod.next_backoff(2) == 4.0
    assert mod.next_backoff(3) == 8.0
    assert mod.next_backoff(20) == 900.0  # السقف
    with pytest.raises(ValueError):
        mod.next_backoff(0)
    with pytest.raises(ValueError):
        mod.next_backoff(1, base_seconds=0)


def test_job_policy_validation_and_retry(mod):
    policy = mod.JobPolicy(max_attempts=3)
    assert policy.should_retry(0) and policy.should_retry(2)
    assert not policy.should_retry(3)
    with pytest.raises(ValueError):
        mod.JobPolicy(max_attempts=0)
    with pytest.raises(ValueError):
        mod.JobPolicy(timeout_seconds=-1)


def test_add_and_due_ordering(mod):
    sched = mod.JobScheduler()
    sched.add("b", "every:100", now=NOW)
    sched.add("a", "every:50", now=NOW)
    due = [job.job_id for job in sched.due_jobs(NOW + 100)]
    assert due == ["a", "b"]
    with pytest.raises(ValueError):
        sched.add("a", "every:5", now=NOW)


def test_cancel_removes_from_due_and_keeps_record(mod):
    sched = mod.JobScheduler()
    sched.add("j", "every:10", now=NOW)
    sched.cancel("j")
    assert sched.due_jobs(NOW + 100) == []
    assert sched.get("j").state == "cancelled"
    with pytest.raises(KeyError):
        sched.get("ghost")


def test_success_reschedules_with_attempts_reset(mod):
    sched = mod.JobScheduler()
    sched.add("j", "every:60", now=NOW)
    sched.mark_started("j")
    sched.mark_failure("j", NOW, "انقطاع شبكة")
    job = sched.get("j")
    assert job.state == "waiting_retry"
    assert job.next_due == NOW + 2.0
    sched.mark_started("j")
    sched.mark_success("j", job.next_due)
    job = sched.get("j")
    assert job.state == "scheduled" and job.attempts == 0
    assert job.next_due == job.next_due and job.last_error == ""


def test_failure_exhausts_after_max_attempts(mod):
    sched = mod.JobScheduler()
    sched.add("j", "every:60", now=NOW, policy=mod.JobPolicy(max_attempts=2))
    sched.mark_started("j")
    assert sched.mark_failure("j", NOW, "خطأ 1") == "waiting_retry"
    sched.mark_started("j")
    assert sched.mark_failure("j", NOW + 2, "خطأ 2") == "exhausted"
    job = sched.get("j")
    assert job.state == "exhausted" and job.next_due == 0.0
    assert sched.due_jobs(NOW + 999) == []


def test_backoff_grows_between_retries(mod):
    sched = mod.JobScheduler()
    sched.add("j", "every:1", now=NOW, policy=mod.JobPolicy(max_attempts=4))
    times = []
    for round_index in range(3):
        sched.mark_started("j")
        state = sched.mark_failure("j", NOW, f"خطأ {round_index}")
        if state == "waiting_retry":
            times.append(sched.get("j").next_due - NOW)
    assert times == [2.0, 4.0, 8.0]


def test_cancelled_job_rejects_lifecycle_calls(mod):
    sched = mod.JobScheduler()
    sched.add("j", "every:10", now=NOW)
    sched.cancel("j")
    with pytest.raises(ValueError):
        sched.mark_success("j", NOW)
    with pytest.raises(ValueError):
        sched.mark_failure("j", NOW, "لا شيء")


def test_resume_cancelled_only(mod):
    sched = mod.JobScheduler()
    sched.add("j", "every:10", now=NOW)
    with pytest.raises(ValueError):
        sched.resume_cancelled("j", NOW)
    sched.cancel("j")
    sched.resume_cancelled("j", NOW + 500)
    job = sched.get("j")
    assert job.state == "scheduled" and job.attempts == 0
    assert job.next_due == NOW + 510


def test_snapshot_lists_everything_sorted(mod):
    sched = mod.JobScheduler()
    sched.add("b", "every:10", now=NOW)
    sched.add("a", "every:20", now=NOW)
    sched.cancel("b")
    snap = sched.snapshot()
    assert [row["job_id"] for row in snap] == ["a", "b"]
    assert snap[1]["state"] == "cancelled"
    assert snap[0]["attempts"] == 0
