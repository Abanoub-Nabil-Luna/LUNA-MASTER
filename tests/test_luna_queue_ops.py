"""اختبارات luna_queue_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_queue_ops import (
    CircularQueue,
    Deque,
    Queue,
    josephus_survivor,
    queue_from_list,
    sliding_window_max,
)


def test_queue_fifo():
    q = Queue()
    q.enqueue(1)
    q.enqueue(2)
    assert q.dequeue() == 1
    assert q.dequeue() == 2


def test_queue_empty():
    try:
        Queue().dequeue()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_queue_front_and_size():
    q = queue_from_list(["a", "b"])
    assert q.front() == "a"
    assert q.size() == 2
    assert q.is_empty() is False


def test_circular_basic():
    cq = CircularQueue(3)
    cq.enqueue(1)
    cq.enqueue(2)
    assert cq.dequeue() == 1
    cq.enqueue(3)
    assert cq.dequeue() == 2
    assert cq.dequeue() == 3
    assert cq.is_empty() is True


def test_circular_full():
    cq = CircularQueue(2)
    cq.enqueue("a")
    cq.enqueue("b")
    assert cq.is_full() is True
    try:
        cq.enqueue("c")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_circular_bad_capacity():
    try:
        CircularQueue(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_circular_empty_dequeue():
    try:
        CircularQueue(2).dequeue()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_deque_both_ends():
    d = Deque()
    d.push_back(1)
    d.push_front(0)
    d.push_back(2)
    assert d.peek_front() == 0
    assert d.peek_back() == 2
    assert d.pop_front() == 0
    assert d.pop_back() == 2
    assert d.size() == 1


def test_deque_empty():
    try:
        Deque().pop_front()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_sliding_window_max():
    assert sliding_window_max([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
    assert sliding_window_max([2, 1], 2) == [2]


def test_sliding_window_bad():
    try:
        sliding_window_max([1], 0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_josephus():
    assert josephus_survivor(5, 2) == 3
    assert josephus_survivor(7, 3) == 4
    assert josephus_survivor(1, 5) == 1


def test_josephus_bad():
    try:
        josephus_survivor(0, 1)
        assert False, "expected ValueError"
    except ValueError:
        pass
