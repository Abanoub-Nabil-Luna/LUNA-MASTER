"""اختبارات luna_rest_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rest_timer import (
    interval_breakdown,
    next_rest_suggestion,
    rest_seconds,
    total_session_time,
)


def test_presets():
    assert rest_seconds("light") == 45
    assert rest_seconds("heavy") == 180
    try:
        rest_seconds("x")
        assert False
    except ValueError:
        pass


def test_breakdown():
    result = interval_breakdown(300, 40, 20)
    assert result == {"cycles": 5, "leftover_work": 0, "leftover_rest": 0}
    result = interval_breakdown(310, 40, 20)
    assert result == {"cycles": 5, "leftover_work": 10, "leftover_rest": 0}
    try:
        interval_breakdown(0, 40, 20)
        assert False
    except ValueError:
        pass


def test_suggestion():
    assert next_rest_suggestion(100, True) == 125
    assert next_rest_suggestion(100, False) == 100
    try:
        next_rest_suggestion(0, False)
        assert False
    except ValueError:
        pass


def test_session():
    assert total_session_time(3, 60, 30) == 240
    assert total_session_time(1, 60, 30) == 60
    try:
        total_session_time(0, 60, 30)
        assert False
    except ValueError:
        pass
