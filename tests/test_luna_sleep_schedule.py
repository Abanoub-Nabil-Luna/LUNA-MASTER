"""اختبارات luna_sleep_schedule — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sleep_schedule import (
    cycle_count,
    minutes_to_clock,
    sleep_debt,
    sleep_duration,
    wake_times,
)


def test_wake_times():
    times = wake_times(1380, cycles=3)
    assert times == [1485, 1575, 1665]
    try:
        wake_times(1380, cycles=0)
        assert False
    except ValueError:
        pass


def test_clock():
    assert minutes_to_clock(0) == "00:00"
    assert minutes_to_clock(720) == "12:00"
    assert minutes_to_clock(1500) == "01:00"


def test_duration():
    assert sleep_duration(1380, 420) == 480
    assert sleep_duration(0, 480) == 480


def test_cycles():
    assert cycle_count(480) == 5
    assert cycle_count(89) == 0
    try:
        cycle_count(-1)
        assert False
    except ValueError:
        pass


def test_debt():
    assert sleep_debt(480, [480, 420, 390]) == 150
    assert sleep_debt(480, [480, 480]) == 0
    try:
        sleep_debt(480, [-1])
        assert False
    except ValueError:
        pass
