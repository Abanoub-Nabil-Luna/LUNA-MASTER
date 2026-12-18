"""اختبارات luna_mood_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mood_tracker import (
    average_mood,
    best_streak,
    mood_label,
    trend,
    valid_mood,
)


def test_valid_mood():
    assert valid_mood(1) is True
    assert valid_mood(5) is True
    assert valid_mood(0) is False
    assert valid_mood(6) is False


def test_average_mood():
    assert average_mood([3, 4, 5]) == 4.0
    assert average_mood([1, 2]) == 1.5
    try:
        average_mood([])
        assert False
    except ValueError:
        pass
    try:
        average_mood([9])
        assert False
    except ValueError:
        pass


def test_mood_label():
    assert mood_label(5) == "great"
    assert mood_label(1) == "low"
    assert mood_label(3) == "neutral"
    try:
        mood_label(0)
        assert False
    except ValueError:
        pass


def test_trend():
    assert trend([2, 3, 4]) == "up"
    assert trend([4, 3, 2]) == "down"
    assert trend([3, 3]) == "flat"
    try:
        trend([3])
        assert False
    except ValueError:
        pass


def test_best_streak():
    assert best_streak([5, 4, 3, 4, 5]) == 2
    assert best_streak([1, 1, 1]) == 0
    assert best_streak([], mood=3) == 0
