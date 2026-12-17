"""اختبارات luna_calendar_conflicts — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calendar_conflicts import (
    can_add,
    find_conflicts,
    free_slots,
    max_concurrent,
    total_busy,
)


def test_conflicts():
    meetings = [(1, 3, "a"), (2, 4, "b"), (5, 6, "c")]
    assert find_conflicts(meetings) == [("a", "b")]
    assert find_conflicts([]) == []


def test_can_add():
    meetings = [(1, 3), (4, 6)]
    assert can_add(meetings, (3, 4)) is True
    assert can_add(meetings, (2, 5)) is False
    assert can_add([], (0, 1)) is True


def test_max_concurrent():
    assert max_concurrent([(0, 30), (5, 10), (15, 20)]) == 2
    assert max_concurrent([(1, 2)]) == 1
    assert max_concurrent([]) == 0


def test_free_slots():
    slots = free_slots([(2, 4)], 0, 9)
    assert (0, 1) in slots and (5, 9) in slots
    assert free_slots([], 0, 5) == [(0, 5)]


def test_total_busy():
    assert total_busy([(1, 3), (2, 5), (7, 8)]) == 5
    assert total_busy([(1, 3), (3, 5)]) == 4
    assert total_busy([]) == 0


def test_bad():
    try:
        can_add([], (5, 2))
        assert False, "expected ValueError"
    except ValueError:
        pass
