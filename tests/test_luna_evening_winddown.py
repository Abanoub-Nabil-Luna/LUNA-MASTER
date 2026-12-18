"""اختبارات luna_evening_winddown — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_evening_winddown import (
    adherence_pct,
    skip_penalty,
    start_before,
    step_order,
    total_minutes,
)


def test_total_minutes():
    assert total_minutes() == 100


def test_start_before():
    assert start_before(23) == 21.33
    assert start_before(0) == 22.33
    try:
        start_before(24)
        assert False
    except ValueError:
        pass


def test_step_order():
    order = step_order()
    assert order[0] == ("screens_off", 60)
    assert order[-1] == ("dim_lights", 10)
    assert len(order) == 4


def test_adherence_pct():
    assert adherence_pct(["reading", "breathing"]) == 100.0
    assert adherence_pct(["reading", "gaming"]) == 50.0
    assert adherence_pct([]) == 0.0


def test_skip_penalty():
    assert skip_penalty(2) == 20.0
    assert skip_penalty(20) == 100.0
    assert skip_penalty(0) == 0.0
    try:
        skip_penalty(-1)
        assert False
    except ValueError:
        pass
