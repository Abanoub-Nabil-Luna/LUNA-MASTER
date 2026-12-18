"""اختبارات luna_meeting_cost — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meeting_cost import (
    agenda_needed,
    meeting_cost,
    meeting_hours,
    shorten_savings,
    weekly_cost,
)


def test_meeting_cost():
    assert meeting_cost(4, 60, 100) == 400.0
    assert meeting_cost(3, 30, 120) == 180.0
    assert meeting_cost(5, 0, 100) == 0.0
    try:
        meeting_cost(0, 60, 100)
        assert False
    except ValueError:
        pass


def test_meeting_hours():
    assert meeting_hours(4, 60) == 4.0
    assert meeting_hours(3, 90) == 4.5
    try:
        meeting_hours(-1, 60)
        assert False
    except ValueError:
        pass


def test_weekly_cost():
    assert weekly_cost(2, 4, 60, 100) == 800.0
    assert weekly_cost(0, 4, 60, 100) == 0.0


def test_shorten_savings():
    assert shorten_savings(4, 60, 100, 15) == 100.0
    try:
        shorten_savings(4, 30, 100, 45)
        assert False
    except ValueError:
        pass


def test_agenda_needed():
    assert agenda_needed(3, 30) is True
    assert agenda_needed(2, 60) is False
    assert agenda_needed(5, 20) is False
