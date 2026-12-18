"""اختبارات luna_intuitive_eating — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_intuitive_eating import (
    eat_now_decision,
    fullness_delta,
    hunger_label,
    mindful_pause,
    portion_by_hunger,
)


def test_hunger_label():
    assert hunger_label(1) == "starving"
    assert hunger_label(3) == "hungry"
    assert hunger_label(5) == "neutral"
    assert hunger_label(7) == "satisfied"
    assert hunger_label(9) == "overfull"
    try:
        hunger_label(0)
        assert False
    except ValueError:
        pass
    try:
        hunger_label(11)
        assert False
    except ValueError:
        pass


def test_eat_now_decision():
    assert eat_now_decision(3) is True
    assert eat_now_decision(1) is False
    assert eat_now_decision(8) is False
    assert eat_now_decision(6) is True


def test_fullness_delta():
    assert fullness_delta(3, 7) == 4
    assert fullness_delta(7, 3) == -4
    assert fullness_delta(5, 5) == 0
    try:
        fullness_delta(0, 5)
        assert False
    except ValueError:
        pass


def test_portion_by_hunger():
    assert portion_by_hunger(3, 200) == 220
    assert portion_by_hunger(4, 200) == 200
    assert portion_by_hunger(8, 200) == 80
    try:
        portion_by_hunger(0, 200)
        assert False
    except ValueError:
        pass


def test_mindful_pause():
    assert mindful_pause(5, 10) is True
    assert mindful_pause(15, 10) is False
    assert mindful_pause(10, 0) is False
    try:
        mindful_pause(-1, 5)
        assert False
    except ValueError:
        pass
