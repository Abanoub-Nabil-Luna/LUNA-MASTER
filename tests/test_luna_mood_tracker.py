"""اختبارات luna_mood_tracker — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_mood_tracker import (
    MoodLog,
    mood_distribution,
    mood_variance,
)


def test_log():
    log = MoodLog()
    log.log(3)
    log.log(4)
    log.log(5)
    assert log.average() == 4.0
    assert log.trend() == "up"
    log.log(5)
    assert log.trend() == "flat"


def test_log_errors():
    log = MoodLog()
    try:
        log.log(0)
        assert False
    except ValueError:
        pass
    try:
        log.log(6)
        assert False
    except ValueError:
        pass


def test_trend_down_and_flat():
    log = MoodLog()
    log.log(4)
    log.log(2)
    assert log.trend() == "down"
    solo = MoodLog()
    solo.log(3)
    assert solo.trend() == "flat"


def test_streak():
    log = MoodLog()
    for score in (4, 5, 3, 4):
        log.log(score)
    assert log.best_streak_above(4) == 2


def test_distribution():
    assert mood_distribution([1, 1, 5]) == {1: 2, 2: 0, 3: 0, 4: 0, 5: 1}
    try:
        mood_distribution([9])
        assert False
    except ValueError:
        pass


def test_variance():
    assert mood_variance([3, 3]) == 0.0
    assert mood_variance([1, 3]) == 1.0
    assert mood_variance([1]) == 0.0

