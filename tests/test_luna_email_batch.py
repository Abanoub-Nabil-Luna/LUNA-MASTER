"""اختبارات luna_email_batch — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_email_batch import (
    batch_minutes,
    batches_needed,
    daily_schedule,
    inbox_zero_check,
    unread_after,
)


def test_batches_needed():
    assert batches_needed(45, 20) == 3
    assert batches_needed(40, 20) == 2
    assert batches_needed(0, 20) == 0
    try:
        batches_needed(10, 0)
        assert False
    except ValueError:
        pass


def test_batch_minutes():
    assert batch_minutes(2) == 60
    assert batch_minutes(0) == 0
    try:
        batch_minutes(-1)
        assert False
    except ValueError:
        pass


def test_daily_schedule():
    assert daily_schedule(3, 10) == [4, 3, 3]
    assert daily_schedule(2, 0) == [0, 0]
    try:
        daily_schedule(0, 10)
        assert False
    except ValueError:
        pass


def test_unread_after():
    assert unread_after(8, 10) == 2
    assert unread_after(15, 10) == 0


def test_inbox_zero_check():
    assert inbox_zero_check(0) is True
    assert inbox_zero_check(1) is False
    try:
        inbox_zero_check(-1)
        assert False
    except ValueError:
        pass
