"""اختبارات luna_deadline_checker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_deadline_checker import (
    delay_days,
    days_remaining,
    is_overdue,
    miss_count,
    sort_by_deadline,
    total_delay,
    urgency_label,
)


def test_overdue():
    assert is_overdue(10, 12) is True
    assert is_overdue(10, 10) is False
    assert is_overdue(10, 8) is False


def test_delay_remaining():
    assert delay_days(10, 13) == 3
    assert delay_days(10, 7) == 0
    assert days_remaining(5, 9) == 4
    assert days_remaining(5, 3) == -2


def test_urgency():
    assert urgency_label(5, 4) == "overdue"
    assert urgency_label(5, 5) == "today"
    assert urgency_label(5, 8) == "soon"
    assert urgency_label(5, 20) == "later"


def test_sort():
    tasks = [("b", 3), ("a", 3), ("c", 1)]
    assert sort_by_deadline(tasks) == [("c", 1), ("a", 3), ("b", 3)]


def test_miss_and_delay():
    tasks = [("x", 10), ("y", 20)]
    actuals = {"x": 15, "y": 18}
    assert miss_count(tasks, actuals) == 1
    assert total_delay(tasks, actuals) == 5


def test_missing_actual():
    try:
        miss_count([("z", 1)], {})
        assert False
    except KeyError:
        pass
