"""اختبارات luna_rest_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_rest_timer import (
    rest_progress,
    rest_seconds,
    session_time,
    timer_display,
    total_rest,
)


def test_rest_seconds():
    assert rest_seconds("strength") == 180
    assert rest_seconds("endurance") == 45
    try:
        rest_seconds("cardio")
        assert False
    except KeyError:
        pass


def test_total_rest():
    assert total_rest(4, "hypertrophy") == 270
    assert total_rest(1, "hypertrophy") == 0
    assert total_rest(0, "strength") == 0


def test_session_time():
    assert session_time(3, 60, "endurance") == 255
    try:
        session_time(0, 60, "strength")
        assert False
    except ValueError:
        pass


def test_timer_display():
    assert timer_display(90) == "1:30"
    assert timer_display(45) == "0:45"
    assert timer_display(3600) == "60:00"
    try:
        timer_display(-1)
        assert False
    except ValueError:
        pass


def test_rest_progress():
    assert rest_progress(45, "endurance") == 100.0
    assert rest_progress(22, "endurance") == 48.9
    assert rest_progress(0, "strength") == 0.0
