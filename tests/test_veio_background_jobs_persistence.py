# -*- coding: utf-8 -*-
"""المهام الخلفية الدائمة — خطة إغلاق القدرات، المرحلة 3.

يثبت أن: حالة المهام تُخزَّن في SQLite، وcheckpoint المنتج يُحفظ ويُنقل،
والإغلاق يعلّم النشطة interrupted (ولا ثقة بحالة نشطة محفوظة عبر إعادة
التشغيل)، والاستعادة صريحة فقط للمهام التي أعلنت قابلية الاستعادة بمفتاح
idempotency — لا إعادة تنفيذ تلقائية أبدًا — وأن فشل المخزن يعطّل الحفظ
دون أن يكسر أي مهمة.
"""
from __future__ import annotations

import sqlite3  # noqa: F401  (used by the exploding-store test)
import threading
import time

import pytest

from veio_background_jobs import (
    ACTIVE_STATES,
    AgentJobError,
    AgentJobRegistry,
    INTERRUPTED_STATE,
    JobResult,
    JobStore,
)


def _wait_terminal(registry, owner, job_id, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        view = registry.wait(owner, job_id, timeout_ms=200)
        if view["status"] not in ACTIVE_STATES:
            return view
    raise AssertionError("job did not settle in time")


def _wait_running(registry, owner, job_id, timeout=5.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        for row in registry.list(owner, limit=10):
            if row["id"] == job_id and row["status"] == "running":
                return
        time.sleep(0.02)
    raise AssertionError("job did not reach running in time")


def _hold_runner(handle, cancel_event):
    """يظل 'running' حتى يُطلب الإلغاء — يحاكي منتجًا طويلًا مطيعًا للإلغاء."""
    cancel_event.wait(30)
    return "cancelled-out"


def _echo_runner(text):
    def runner(handle, _cancel_event):
        handle.append(text)
        return f"echo:{text}"
    return runner


def test_lifecycle_is_persisted_with_result(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    registry = AgentJobRegistry(store=store)
    job_id = registry.start("echo", "مهمة صدى", "chat-1", _echo_runner("مرحبا"))
    view = _wait_terminal(registry, "chat-1", job_id)

    assert view["status"] == "completed"
    row = store.get(job_id)
    assert row is not None and row["status"] == "completed"
    assert row["result"] == "echo:مرحبا"
    assert registry.integrity_report()["persistence"] is True
    registry.close()
    store.close()


def test_resumable_requires_idempotency_key():
    registry = AgentJobRegistry()
    with pytest.raises(AgentJobError) as excinfo:
        registry.start("echo", "مهمة", "chat-1", _echo_runner("x"), resumable=True)
    assert excinfo.value.code == "JOB_IDEMPOTENCY_REQUIRED"


def test_checkpoint_is_stored_and_validated(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    registry = AgentJobRegistry(store=store)

    def runner(handle, cancel_event):
        handle.checkpoint({"stage": "half", "done": 2})
        handle.raise_if_cancelled()
        return "done"

    job_id = registry.start("work", "عمل", "chat-1", runner, resumable=True, idempotency_key="k1")
    _wait_terminal(registry, "chat-1", job_id)
    row = store.get(job_id)
    assert row["checkpoint"] == {"stage": "half", "done": 2}

    with pytest.raises(AgentJobError):
        registry._checkpoint(job_id, "not-an-object")
    big = {"blob": "x" * 5000}
    with pytest.raises(AgentJobError):
        registry._checkpoint(job_id, big)
    registry.close()
    store.close()


def test_close_marks_active_jobs_interrupted_in_store(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    registry = AgentJobRegistry(store=store)
    job_id = registry.start("slow", "بطيئة", "chat-1", _hold_runner,
                            resumable=True, idempotency_key="slow-1")
    _wait_running(registry, "chat-1", job_id)
    registry.close()

    row = store.get(job_id)
    assert row["status"] == INTERRUPTED_STATE
    assert row["resumable"] is True and row["idempotency_key"] == "slow-1"
    store.close()


def test_recover_marks_active_rows_interrupted_without_reexecution(tmp_path):
    path = tmp_path / "jobs.sqlite3"
    store = JobStore(path)
    first = AgentJobRegistry(store=store)
    job_id = first.start("slow", "بطيئة", "chat-1",
                         lambda handle, cancel: "ok",
                         resumable=True, idempotency_key="slow-1")
    _wait_terminal(first, "chat-1", job_id)
    # محاكاة انهيار عملية: صف ظل 'running' في المخزن بعد موت العملية فجأة
    row = store.get(job_id)
    row["status"] = "running"
    assert store.upsert(row)
    first.close()
    store.close()

    reopened = JobStore(path)
    summary = AgentJobRegistry(store=reopened).recover()
    assert summary["interrupted"] == 1 and summary["resumable"] == 1
    row = reopened.get(job_id)
    assert row["status"] == INTERRUPTED_STATE
    reopened.close()


def test_resume_reruns_explicitly_and_carries_checkpoint(tmp_path):
    path = tmp_path / "jobs.sqlite3"
    store = JobStore(path)
    first = AgentJobRegistry(store=store)

    def runner(handle, cancel_event):
        handle.checkpoint({"done": 3})
        return JobResult(result="finished", status="completed", detail="ok")

    job_id = first.start("work", "عمل", "chat-1", runner, resumable=True, idempotency_key="k-1")
    _wait_terminal(first, "chat-1", job_id)
    first.kill("chat-1", job_id, "توقيف")  # لن يفعل شيئًا لهدف منتهٍ؛ فقط غطاء
    first.close()

    # محاكاة انقطاع: علّمها interrupted يدويًا كما يفعل close() أثناء تشغيل حقيقي
    row = store.get(job_id)
    row["status"] = INTERRUPTED_STATE
    store.upsert(row)

    second = AgentJobRegistry(store=store)
    seen = {}

    def resumed_runner(handle, cancel_event):
        seen["checkpoint"] = handle.previous_checkpoint
        seen["key"] = handle.idempotency_key
        return "resumed-ok"

    outcome = second.resume("chat-1", job_id, resumed_runner)
    assert outcome["resume_count"] == 1
    view = _wait_terminal(second, "chat-1", job_id)
    assert view["status"] == "completed"
    assert seen["checkpoint"] == {"done": 3}
    assert seen["key"] == "k-1"
    assert store.get(job_id)["resume_count"] == 1
    second.close()
    store.close()


def test_resume_refuses_unsafe_and_foreign_requests(tmp_path):
    store = JobStore(tmp_path / "jobs.sqlite3")
    registry = AgentJobRegistry(store=store)
    safe_id = registry.start("echo", "آمنة", "chat-1", _echo_runner("x"),
                             resumable=True, idempotency_key="safe-1")
    unsafe_id = registry.start("echo", "غير آمنة", "chat-1", _echo_runner("y"))
    for job_id in (safe_id, unsafe_id):
        _wait_terminal(registry, "chat-1", job_id)
        row = store.get(job_id)
        row["status"] = INTERRUPTED_STATE
        store.upsert(row)

    with pytest.raises(AgentJobError) as foreign:
        registry.resume("chat-2", safe_id, _echo_runner("z"))
    assert foreign.value.code == "JOB_NOT_FOUND"
    with pytest.raises(AgentJobError) as not_resumable:
        registry.resume("chat-1", unsafe_id, _echo_runner("z"))
    assert not_resumable.value.code == "JOB_NOT_RESUMABLE"
    registry.close()
    store.close()


def test_list_merges_interrupted_store_rows(tmp_path):
    path = tmp_path / "jobs.sqlite3"
    store = JobStore(path)
    first = AgentJobRegistry(store=store)
    job_id = first.start("slow", "بطيئة", "chat-1", _hold_runner,
                         resumable=True, idempotency_key="slow-1")
    _wait_running(first, "chat-1", job_id)
    first.close()  # تسجيلها interrupted في المخزن

    second = AgentJobRegistry(store=store)
    rows = second.list("chat-1")
    assert any(row["id"] == job_id and row["status"] == INTERRUPTED_STATE for row in rows)
    interrupted = second.list_interrupted("chat-1")
    assert interrupted and interrupted[0]["id"] == job_id
    assert interrupted[0]["params"] == {} or isinstance(interrupted[0]["params"], dict)
    assert second.list("chat-2") == []
    second.close()
    store.close()


def test_store_failure_disables_persistence_without_breaking_jobs(tmp_path):
    class ExplodingStore:
        available = True

        def upsert(self, fields):
            raise sqlite3_error

        def get(self, job_id):
            return None

        def load_status(self, status, owner=None, limit=100):
            return []

        def close(self):
            self.available = False

    sqlite3_error = RuntimeError("disk on fire")
    store = ExplodingStore()
    registry = AgentJobRegistry(store=store)  # type: ignore[arg-type]
    job_id = registry.start("echo", "مهمة", "chat-1", _echo_runner("مرحبا"))
    view = _wait_terminal(registry, "chat-1", job_id)
    assert view["status"] == "completed"
    assert registry.integrity_report()["persistence"] is False


def test_wake_flag_reaches_settled_notice_only_on_completion(tmp_path):
    registry = AgentJobRegistry(store=JobStore(tmp_path / "jobs.sqlite3"))
    notices = []
    registry.subscribe(notices.append)
    job_id = registry.start("echo", "مهمة", "chat-1", _echo_runner("x"),
                            wake_on_complete=True)
    _wait_terminal(registry, "chat-1", job_id)
    settled = next(item for item in notices if item.get("event") == "job.settled")
    assert settled["wake"] is True

    killed_notices = []
    registry.subscribe(killed_notices.append)
    killed_id = registry.start("slow", "بطيئة", "chat-1", _hold_runner, wake_on_complete=True)
    _wait_running(registry, "chat-1", killed_id)
    registry.kill("chat-1", killed_id, "إلغاء")
    _wait_terminal(registry, "chat-1", killed_id)
    killed_settled = next(item for item in killed_notices if item.get("event") == "job.settled")
    assert "wake" not in killed_settled
    registry.close()
