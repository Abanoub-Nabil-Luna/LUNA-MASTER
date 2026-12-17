"""اختبارات luna_calendar_free_slots — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calendar_free_slots import (
    busy_percentage,
    free_slots,
    merge_busy,
    next_available,
    slots_between,
)


def test_merge_busy():
    assert merge_busy([(540, 600), (570, 630), (700, 720)]) == [(540, 630), (700, 720)]
    assert merge_busy([]) == []


def test_free_slots():
    free = free_slots([(540, 600)], day_start=540, day_end=720, min_duration=30)
    assert free == [(600, 720)]


def test_min_duration_filter():
    free = free_slots([(540, 560)], day_start=540, day_end=600, min_duration=30)
    assert free == [(560, 600)]


def test_slots_between():
    slots = slots_between([(540, 570)], [(600, 630)], 30, day_start=540, day_end=660)
    assert (570, 600) == slots[0]
    assert (630, 660) == slots[1]


def test_next_available():
    assert next_available([(540, 600)], 30, day_start=540, day_end=660) == (600, 630)
    assert next_available([(540, 660)], 30, day_start=540, day_end=660) is None


def test_busy_percentage():
    assert busy_percentage([(540, 630)]) == 50.0
    assert busy_percentage([]) == 0.0
    try:
        busy_percentage([], day_start=100, day_end=100)
        assert False
    except ValueError:
        pass
