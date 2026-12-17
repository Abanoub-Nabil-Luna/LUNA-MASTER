"""اختبارات luna_task_queue — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_task_queue import TaskQueue


def test_add_returns_ids():
    q = TaskQueue()
    assert q.add("a") == 1
    assert q.add("b") == 2
    assert q.count() == 2


def test_take_priority_order():
    q = TaskQueue()
    q.add("low", priority=9)
    q.add("high", priority=1)
    q.add("mid", priority=5)
    task = q.take()
    assert task["payload"] == "high"
    assert task["status"] == "running"


def test_take_fifo_within_priority():
    q = TaskQueue()
    q.add("first", priority=3)
    q.add("second", priority=3)
    assert q.take()["payload"] == "first"


def test_take_empty():
    assert TaskQueue().take() is None


def test_complete_flow():
    q = TaskQueue()
    tid = q.add("job")
    q.take()
    assert q.complete(tid) is True
    assert q.count("done") == 1


def test_fail_requeues_then_dead():
    q = TaskQueue()
    tid = q.add("flaky", max_attempts=2)
    q.take()
    assert q.fail(tid) == "requeued"
    q.take()
    assert q.fail(tid) == "dead"
    assert q.count("dead") == 1
    assert len(q.dead_tasks()) == 1


def test_fail_unknown():
    try:
        TaskQueue().fail(99)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_complete_unknown():
    try:
        TaskQueue().complete(99)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_peek():
    q = TaskQueue()
    q.add("x", priority=2)
    assert q.peek()["payload"] == "x"
    assert q.count("pending") == 1


def test_pending_ids_sorted():
    q = TaskQueue()
    q.add("a", priority=5)
    q.add("b", priority=1)
    q.add("c", priority=5)
    assert q.pending_ids() == [2, 1, 3]


def test_clear_done():
    q = TaskQueue()
    tid = q.add("x")
    q.take()
    q.complete(tid)
    q.clear_done()
    assert q.count() == 0


def test_stats():
    q = TaskQueue()
    q.add("a")
    q.add("b", priority=1)
    q.take()
    stats = q.stats()
    assert stats.get("running") == 1
    assert stats.get("pending") == 1


def test_max_attempts_validation():
    try:
        TaskQueue().add("x", max_attempts=0)
        assert False, "expected ValueError"
    except ValueError:
        pass
