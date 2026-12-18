"""اختبارات luna_plank_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_plank_timer import (
    plank_level,
    progression,
    rest_between,
    session_plan,
    total_session,
)


def test_plank_level():
    assert plank_level(20) == "beginner"
    assert plank_level(45) == "intermediate"
    assert plank_level(90) == "advanced"
    assert plank_level(150) == "elite"
    assert plank_level(0) == "beginner"
    try:
        plank_level(-5)
        assert False
    except ValueError:
        pass


def test_session_plan():
    assert session_plan(100) == [70, 70, 70]
    assert session_plan(10, 2) == [10, 10]
    assert session_plan(5)[0] == 10
    try:
        session_plan(0)
        assert False
    except ValueError:
        pass


def test_progression():
    assert progression(60, 4) == 80
    assert progression(60, 0) == 60
    try:
        progression(-1, 1)
        assert False
    except ValueError:
        pass


def test_rest_between():
    assert rest_between(3, 45) == 90
    assert rest_between(1, 45) == 0
    try:
        rest_between(0, 45)
        assert False
    except ValueError:
        pass


def test_total_session():
    assert total_session(100) == 210 + 90
    assert total_session(100, sets=1) == 70
