"""اختبارات luna_priority_queue — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_priority_queue import (
    PriorityQueue,
    heapsort,
    k_smallest,
    merge_sorted_lists,
    task_scheduler,
)


def test_push_pop_order():
    pq = PriorityQueue()
    pq.push(5, "a")
    pq.push(1, "b")
    pq.push(3, "c")
    assert pq.pop() == (1, "b")
    assert pq.pop() == (3, "c")
    assert pq.pop() == (5, "a")


def test_pop_empty():
    try:
        PriorityQueue().pop()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_peek():
    pq = PriorityQueue()
    assert pq.peek() is None
    pq.push(2, "x")
    pq.push(1, "y")
    assert pq.peek() == (1, "y")
    assert pq.size() == 2


def test_stability_by_insertion_value():
    pq = PriorityQueue()
    pq.push(1, "first")
    pq.push(1, "second")
    assert pq.pop()[1] == "first"


def test_to_sorted_list():
    pq = PriorityQueue()
    for p in [7, 2, 9, 1]:
        pq.push(p, p)
    assert pq.to_sorted_list() == [(1, 1), (2, 2), (7, 7), (9, 9)]
    assert pq.is_empty() is True


def test_heapsort():
    assert heapsort([5, 3, 8, 1, 9, 2]) == [1, 2, 3, 5, 8, 9]
    assert heapsort([]) == []
    assert heapsort([1]) == [1]


def test_k_smallest():
    assert k_smallest([7, 10, 4, 3, 20, 15], 3) == [3, 4, 7]
    assert k_smallest([1, 2], 5) == [1, 2]
    assert k_smallest([1], 0) == []


def test_k_smallest_bad():
    try:
        k_smallest([1], -1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_merge_sorted_lists():
    out = merge_sorted_lists([[1, 4, 7], [2, 5, 8], [3, 6, 9]])
    assert out == [1, 2, 3, 4, 5, 6, 7, 8, 9]
    assert merge_sorted_lists([[], [1]]) == [1]
    assert merge_sorted_lists([]) == []


def test_task_scheduler():
    tasks = [(3, "email"), (1, "backup"), (2, "report")]
    assert task_scheduler(tasks, 2) == ["backup", "report"]
    assert task_scheduler(tasks, 10) == ["backup", "report", "email"]
