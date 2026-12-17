# -*- coding: utf-8 -*-
"""اختبارات طابور مهام المزامنة (pytest)."""

import pytest

from modules.core.loky_link_queue import SyncTaskQueue, Task


def test_priority_order_then_fifo():
    q = SyncTaskQueue()
    q.push("t1", "sync", priority=5)
    q.push("t2", "sync", priority=1)
    q.push("t3", "sync", priority=5)
    assert q.pop().task_id == "t2"
    assert q.pop().task_id == "t1"  # نفس الأولوية: الأقدم أولًا
    assert q.pop().task_id == "t3"
    assert q.pop() is None


def test_replace_same_id():
    q = SyncTaskQueue()
    assert q.push("t1", "sync", priority=9)
    assert q.push("t1", "sync", priority=0)
    assert q.size() == 1
    assert q.pop().priority == 0


def test_cap_enforced():
    q = SyncTaskQueue(max_size=2)
    q.push("a", "sync")
    q.push("b", "sync")
    assert q.push("c", "sync") is False
    # استبدال موجود مسموح حتى عند الامتلاء
    assert q.push("a", "sync") is True


def test_payload_limit():
    q = SyncTaskQueue()
    assert q.push("t", "sync", "x" * 4096) is True
    assert q.push("t2", "sync", "x" * 4097) is False


def test_priority_range():
    q = SyncTaskQueue()
    assert q.push("t", "sync", priority=10) is False
    assert q.push("t", "sync", priority=-1) is False
    assert q.push("t", "sync", priority=0) is True


def test_retry_exhaustion():
    q = SyncTaskQueue(max_attempts=3)
    q.push("t", "sync")
    task = q.pop()
    assert task is not None
    assert q.retry_push(task) is True
    task2 = q.pop()
    assert q.retry_push(task2) is True
    task3 = q.pop()
    assert q.retry_push(task3) is False  # المحاولة الثالثة فشلت: يُهجر
    assert q.size() == 0


def test_kinds_and_clear():
    q = SyncTaskQueue()
    q.push("t1", "upload")
    q.push("t2", "sync")
    assert q.kinds() == ["sync", "upload"]
    assert q.contains("t1")
    q.clear()
    assert q.size() == 0
    assert not q.contains("t1")


def test_invalid_push():
    q = SyncTaskQueue()
    assert q.push("", "sync") is False
    assert q.push("t", "") is False


def test_task_dataclass_defaults():
    t = Task("x", "kind")
    assert t.priority == 5 and t.attempts == 0 and t.payload == ""
