"""اختبارات luna_happy_number — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_happy_number import (
    happy_sequence,
    happiness_steps,
    is_happy,
    unhappy_cycle,
)


def test_happy():
    assert is_happy(1) is True
    assert is_happy(7) is True
    assert is_happy(19) is True
    assert is_happy(100) is True
    assert is_happy(2) is False
    assert is_happy(4) is False
    assert is_happy(0) is False
    assert is_happy(-7) is False


def test_sequence():
    assert happy_sequence(5) == [1, 7, 10, 13, 19]
    assert happy_sequence(0) == []


def test_cycle():
    cycle = unhappy_cycle()
    assert 4 in cycle and 16 in cycle and 37 in cycle
    assert len(cycle) == 8


def test_steps():
    assert happiness_steps(1) == 0
    assert happiness_steps(7) == 5
    assert happiness_steps(2) == -1


def test_bad():
    try:
        happiness_steps(0)
        assert False, "expected ValueError"
    except ValueError:
        pass
