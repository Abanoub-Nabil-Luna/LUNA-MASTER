# -*- coding: utf-8 -*-
"""اختبارات طابور الأولوية النموذجي — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_priority_queue_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_priority_queue_model", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T0 = "2026-12-17T10:00:00"
T1 = "2026-12-17T10:01:00"


def task(name="مهمة", priority=5, ts=T0):
    return {"name": name, "priority": priority, "ts": ts}


def test_pop_order_priority_then_age_then_name(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("متأخر", priority=3, ts=T1))
    queue.push(task("عاجل", priority=0, ts=T1))
    queue.push(task("عاجل-قديم", priority=0, ts=T0))
    assert queue.pop().name == "عاجل-قديم"
    assert queue.pop().name == "عاجل"
    assert queue.pop().name == "متأخر"


def test_same_priority_older_first(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("جديد", priority=2, ts=T1))
    queue.push(task("قديم", priority=2, ts=T0))
    assert queue.pop().name == "قديم"


def test_same_priority_and_ts_name_order(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("ب", priority=2, ts=T0))
    queue.push(task("أ", priority=2, ts=T0))
    assert queue.pop().name == "أ"


def test_duplicate_name_rejected(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("مهمة"))
    with pytest.raises(mod.QueueError):
        queue.push(task("مهمة", priority=1, ts=T1))


def test_push_validation(mod):
    queue = mod.PriorityQueueModel()
    with pytest.raises(mod.QueueError):
        queue.push({"priority": 1, "ts": T0})
    with pytest.raises(mod.QueueError):
        queue.push(task(priority=-1))
    with pytest.raises(mod.QueueError):
        queue.push(task(priority=10))
    with pytest.raises(mod.QueueError):
        queue.push(task(ts="تالف"))
    with pytest.raises(mod.QueueError):
        queue.push("ليست خريطة")


def test_peek_does_not_remove(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("وحيدة"))
    assert queue.peek().name == "وحيدة"
    assert len(queue) == 1
    with pytest.raises(mod.QueueError):
        mod.PriorityQueueModel().peek()


def test_pop_empty_rejected(mod):
    with pytest.raises(mod.QueueError):
        mod.PriorityQueueModel().pop()


def test_remove_by_name(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("أ"))
    queue.push(task("ب"))
    removed = queue.remove("أ")
    assert removed.name == "أ" and len(queue) == 1
    with pytest.raises(mod.QueueError):
        queue.remove("غائب")


def test_snapshot_sorted(mod):
    queue = mod.PriorityQueueModel()
    queue.push(task("ب", priority=4))
    queue.push(task("أ", priority=1))
    snap = queue.snapshot()
    assert [entry["name"] for entry in snap] == ["أ", "ب"]
    assert set(snap[0]) == {"name", "priority", "ts"}


def test_drain(mod):
    queue = mod.PriorityQueueModel()
    for name in ("ثالث", "أول", "ثانٍ"):
        queue.push(task(name, priority=0, ts=T0))
    assert mod.drain(queue, limit=2) == ["أول", "ثانٍ"]
    assert mod.drain(queue) == ["ثالث"]
    assert mod.drain(queue) == []
    with pytest.raises(mod.QueueError):
        mod.drain(queue, limit=-1)
