"""اختبارات luna_screen_time — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_screen_time import (
    app_share,
    cut_plan,
    daily_average,
    over_limit,
    weekly_total,
)


def test_over_limit():
    assert over_limit(7) is True
    assert over_limit(6) is False
    assert over_limit(0) is False
    try:
        over_limit(-1)
        assert False
    except ValueError:
        pass


def test_weekly_total():
    assert weekly_total([1, 2, 3]) == 6.0
    assert weekly_total([0.5, 0.25]) == 0.75
    assert weekly_total([]) == 0.0


def test_daily_average():
    assert daily_average([2, 4, 6]) == 4.0
    try:
        daily_average([])
        assert False
    except ValueError:
        pass


def test_cut_plan():
    assert cut_plan(5) == {"status": "ok", "cut_minutes": 0}
    assert cut_plan(8) == {"status": "over", "cut_minutes": 120}
    try:
        cut_plan(-1)
        assert False
    except ValueError:
        pass


def test_app_share():
    share = app_share({"chat": 30, "video": 70})
    assert share == {"chat": 30.0, "video": 70.0}
    assert app_share({}) == {}
    try:
        app_share("x")
        assert False
    except ValueError:
        pass
