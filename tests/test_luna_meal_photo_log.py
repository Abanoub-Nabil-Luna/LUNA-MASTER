"""اختبارات luna_meal_photo_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_meal_photo_log import (
    day_summary,
    entry,
    late_meal_flag,
    missing_meals,
    photo_streak,
)


def test_entry():
    item = entry(8, "breakfast", 400)
    assert item == {"hour": 8, "meal": "breakfast", "calories": 400.0}
    try:
        entry(24, "lunch", 300)
        assert False
    except ValueError:
        pass
    try:
        entry(8, "feast", 300)
        assert False
    except ValueError:
        pass
    try:
        entry(8, "lunch", -1)
        assert False
    except ValueError:
        pass


def test_day_summary():
    log = [entry(8, "breakfast", 400), entry(13, "lunch", 300)]
    summary = day_summary(log)
    assert summary == {"total": 700.0, "count": 2}
    assert day_summary([]) == {"total": 0.0, "count": 0}


def test_missing_meals():
    log = [entry(8, "breakfast", 400), entry(13, "lunch", 300)]
    assert missing_meals(log) == ["dinner"]
    assert missing_meals([]) == ["breakfast", "lunch", "dinner"]
    full = [entry(8, "breakfast", 1), entry(13, "lunch", 1), entry(20, "dinner", 1)]
    assert missing_meals(full) == []


def test_photo_streak():
    assert photo_streak(["2024-01-01", "2024-01-02", "2024-01-05"]) == 2
    assert photo_streak([]) == 0
    assert photo_streak(["2024-01-01"]) == 1


def test_late_meal_flag():
    assert late_meal_flag(22) is True
    assert late_meal_flag(20) is False
    assert late_meal_flag(21) is False
    try:
        late_meal_flag(25)
        assert False
    except ValueError:
        pass
