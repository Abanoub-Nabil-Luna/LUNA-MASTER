"""اختبارات luna_activity_select — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_activity_select import (
    can_attend_all,
    max_activities_count,
    meeting_rooms_needed,
    min_platforms,
    select_max_activities,
)


def test_select():
    activities = [(1, 3), (2, 4), (3, 5), (0, 7), (5, 8)]
    assert select_max_activities(activities) == [(1, 3), (3, 5), (5, 8)]
    assert select_max_activities([]) == []


def test_count():
    assert max_activities_count([(1, 2), (2, 3), (3, 4)]) == 3
    assert max_activities_count([(1, 10), (2, 3), (4, 5)]) == 2


def test_rooms():
    assert meeting_rooms_needed([(0, 30), (5, 10), (15, 20)]) == 2
    assert meeting_rooms_needed([(0, 1)]) == 1
    assert meeting_rooms_needed([(0, 1), (1, 2)]) == 1


def test_platforms():
    assert min_platforms([900, 940, 950, 1100], [910, 1200, 1120, 1130]) == 3
    assert min_platforms([1000], [1010]) == 1
    assert min_platforms([], []) == 0


def test_can_attend():
    assert can_attend_all([(0, 30), (30, 40)]) is True
    assert can_attend_all([(0, 30), (5, 10)]) is False
    assert can_attend_all([]) is True


def test_bad():
    try:
        select_max_activities([(5, 2)])
        assert False, "expected ValueError"
    except ValueError:
        pass
