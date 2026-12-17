"""اختبارات luna_workout_log — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_workout_log import (
    add_entry,
    by_activity,
    longest_session,
    total_calories,
    total_minutes,
)


def _log():
    log = []
    add_entry(log, "run", 30, 300)
    add_entry(log, "swim", 45, 350)
    add_entry(log, "run", 20, 180)
    return log


def test_add_entry():
    log = add_entry([], "walk", 15, 60)
    assert log == [{"activity": "walk", "minutes": 15.0, "calories": 60.0}]
    try:
        add_entry([], "run", -5, 100)
        assert False
    except ValueError:
        pass
    try:
        add_entry([], "", 10, 50)
        assert False
    except ValueError:
        pass


def test_totals():
    log = _log()
    assert total_minutes(log) == 95.0
    assert total_calories(log) == 830.0
    assert total_minutes([]) == 0.0


def test_longest_session():
    log = _log()
    assert longest_session(log)["activity"] == "swim"
    assert longest_session([]) is None


def test_by_activity():
    totals = by_activity(_log())
    assert totals == {"run": 50.0, "swim": 45.0}
    assert by_activity([]) == {}
