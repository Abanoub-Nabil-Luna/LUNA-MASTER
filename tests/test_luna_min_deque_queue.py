"""اختبارات luna_min_deque_queue — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_min_deque_queue import (
    MinDeque,
    max_sliding_abs_diff,
    window_minimums,
)


def test_push_min():
    dq = MinDeque()
    dq.push_back(3)
    dq.push_back(1)
    dq.push_back(2)
    assert dq.get_min() == 1
    assert len(dq) == 3


def test_front_push():
    dq = MinDeque()
    dq.push_front(5)
    dq.push_back(2)
    assert dq.get_min() == 2
    dq.pop_back()
    assert dq.get_min() == 5


def test_pop_updates():
    dq = MinDeque()
    dq.push_back(4)
    dq.push_back(1)
    dq.pop_back()
    assert dq.get_min() == 4


def test_empty_errors():
    dq = MinDeque()
    assert dq.get_min() is None
    try:
        dq.pop_front()
        assert False
    except IndexError:
        pass
    try:
        dq.pop_back()
        assert False
    except IndexError:
        pass


def test_window_mins():
    assert window_minimums([2, 3, 1, 4], 2) == [2, 1, 1]
    assert window_minimums([5], 1) == [5]
    try:
        window_minimums([1], 0)
        assert False
    except ValueError:
        pass


def test_sliding_diff():
    assert max_sliding_abs_diff([1, 5, 2], 2) == [4, 3]

