"""اختبارات luna_circular_buffer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_circular_buffer import CircularBuffer, circular_distance, moving_window_last


def test_basic():
    buffer = CircularBuffer(3)
    buffer.append(1)
    buffer.append(2)
    buffer.append(3)
    assert buffer.to_list() == [1, 2, 3]
    assert len(buffer) == 3
    assert bool(buffer) is True


def test_overwrite():
    buffer = CircularBuffer(3)
    for value in (1, 2, 3, 4, 5):
        buffer.append(value)
    assert buffer.to_list() == [3, 4, 5]
    assert buffer.popleft() == 3
    assert buffer.to_list() == [4, 5]


def test_empty():
    buffer = CircularBuffer(2)
    assert buffer.to_list() == []
    assert bool(buffer) is False
    try:
        buffer.popleft()
        assert False, "expected IndexError"
    except IndexError:
        pass


def test_bad_capacity():
    try:
        CircularBuffer(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_window():
    assert moving_window_last([1, 2, 3, 4, 5], 3) == [3, 4, 5]
    assert moving_window_last([], 2) == []


def test_distance():
    assert circular_distance(0, 3, 10) == 3
    assert circular_distance(9, 1, 10) == 2
    assert circular_distance(5, 5, 10) == 0
