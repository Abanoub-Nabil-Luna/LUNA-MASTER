"""اختبارات luna_meeting_rooms_needed — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meeting_rooms_needed import (
    can_attend_all,
    max_overlap,
    merge_free_slots,
    min_meeting_rooms,
    total_busy_minutes,
)


def test_min_rooms():
    assert min_meeting_rooms([(0, 30), (5, 10), (15, 20)]) == 2
    assert min_meeting_rooms([(7, 10), (2, 4)]) == 1
    assert min_meeting_rooms([]) == 0


def test_attend():
    assert can_attend_all([(0, 30), (5, 10)]) is False
    assert can_attend_all([(0, 5), (5, 10)]) is True
    assert can_attend_all([]) is True


def test_free_slots():
    free = merge_free_slots([(60, 120), (180, 240)], day_start=0, day_end=300)
    assert free == [(0, 60), (120, 180), (240, 300)]


def test_max_overlap():
    assert max_overlap([(0, 30), (5, 10), (15, 20)]) == 2
    assert max_overlap([(1, 2)]) == 1
    assert max_overlap([]) == 0


def test_busy_minutes():
    assert total_busy_minutes([(0, 10), (5, 15), (20, 30)]) == 25
    assert total_busy_minutes([]) == 0
