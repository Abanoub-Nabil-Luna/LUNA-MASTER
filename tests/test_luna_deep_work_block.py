"""اختبارات luna_deep_work_block — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_deep_work_block import (
    block_length,
    blocks_in,
    day_schedule,
    focus_score,
    weekly_deep_hours,
)


def test_block_length():
    assert block_length() == 90


def test_blocks_in():
    assert blocks_in(11) == 5
    assert blocks_in(1.5) == 1
    assert blocks_in(0) == 0
    try:
        blocks_in(-1)
        assert False
    except ValueError:
        pass


def test_day_schedule():
    schedule = day_schedule(9, 2)
    assert schedule[0]["start"] == 9.0
    assert schedule[1]["start"] == 11.83
    try:
        day_schedule(9, 0)
        assert False
    except ValueError:
        pass


def test_focus_score():
    assert focus_score(3, 3) == 100.0
    assert focus_score(1, 4) == 25.0
    assert focus_score(5, 3) == 100.0
    try:
        focus_score(1, 0)
        assert False
    except ValueError:
        pass


def test_weekly_deep_hours():
    assert weekly_deep_hours(2, 5) == 15.0
    assert weekly_deep_hours(0, 5) == 0.0
