"""اختبارات luna_hiit_timer — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hiit_timer import (
    cycle_count,
    emom,
    phase_seconds,
    tabata,
    total_seconds,
)


def test_phase_seconds():
    assert phase_seconds(20, 10, 4) == [20, 10, 20, 10, 20, 10, 20]
    assert phase_seconds(30, 15, 1) == [30]
    assert len(phase_seconds(20, 10, 8)) == 15
    try:
        phase_seconds(20, 10, 0)
        assert False
    except ValueError:
        pass


def test_total_seconds():
    assert total_seconds([20, 10, 20]) == 50
    assert total_seconds([]) == 0
    try:
        total_seconds([-5])
        assert False
    except ValueError:
        pass


def test_tabata():
    protocol = tabata()
    assert len(protocol) == 15
    assert total_seconds(protocol) == 230
    assert protocol[0] == 20 and protocol[1] == 10


def test_emom():
    assert emom(3) == [60, 60, 60]
    assert total_seconds(emom(5)) == 300
    try:
        emom(0)
        assert False
    except ValueError:
        pass


def test_cycle_count():
    assert cycle_count(2, 30) == 4
    assert cycle_count(1, 45) == 1
    assert cycle_count(0, 30) == 0
    try:
        cycle_count(1, 0)
        assert False
    except ValueError:
        pass
