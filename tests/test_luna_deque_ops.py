"""اختبارات luna_deque_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_deque_ops import (
    DequeOps,
    palindrome_via_deque,
    sliding_max,
    sliding_min,
)


def test_push_pop():
    dq = DequeOps()
    dq.push_back(1)
    dq.push_front(0)
    assert dq.to_list() == [0, 1]
    assert dq.pop_front() == 0
    assert dq.pop_back() == 1
    assert len(dq) == 0


def test_peek_empty():
    dq = DequeOps()
    assert dq.peek_front() is None
    assert dq.peek_back() is None
    try:
        dq.pop_front()
        assert False
    except IndexError:
        pass


def test_rotate():
    dq = DequeOps([1, 2, 3, 4])
    dq.rotate(1)
    assert dq.to_list() == [4, 1, 2, 3]
    dq.rotate(-1)
    assert dq.to_list() == [1, 2, 3, 4]


def test_sliding_max():
    assert sliding_max([1, 3, -1, -3, 5, 3, 6, 7], 3) == [3, 3, 5, 5, 6, 7]
    assert sliding_max([4], 1) == [4]


def test_sliding_min():
    assert sliding_min([1, 3, -1, -3, 5, 3, 6, 7], 3) == [-1, -3, -3, -3, 3, 3]


def test_palindrome():
    assert palindrome_via_deque("level") is True
    assert palindrome_via_deque("Level") is True
    assert palindrome_via_deque("hello") is False
