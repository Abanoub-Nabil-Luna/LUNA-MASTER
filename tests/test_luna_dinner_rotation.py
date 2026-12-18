"""اختبارات luna_dinner_rotation — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_dinner_rotation import (
    cuisine_balance,
    leftover_plan,
    portion_flag,
    repeat_gap,
    rotate,
)


def test_rotate():
    rotation = rotate(["curry", "grill", "soup"])
    assert rotation == ["curry", "grill", "soup", "curry", "grill", "soup", "curry"]
    assert rotate(["soup"], 3) == ["soup", "soup", "soup"]
    try:
        rotate([])
        assert False
    except ValueError:
        pass


def test_repeat_gap():
    assert repeat_gap(["a", "b", "a"]) == 2
    assert repeat_gap(["a", "b", "c"]) is None
    assert repeat_gap(["a", "b", "a", "b"]) == 2
    assert repeat_gap([]) is None


def test_cuisine_balance():
    balance = cuisine_balance(["soup", "grill"])
    assert balance == {"mediterranean": 2}
    balance3 = cuisine_balance(["pasta", "soup", "curry"])
    assert balance3 == {"italian": 1, "mediterranean": 1, "indian": 1}
    try:
        cuisine_balance(["sushi"])
        assert False
    except KeyError:
        pass


def test_portion_flag():
    assert portion_flag(300) == "light"
    assert portion_flag(400) == "moderate"
    assert portion_flag(700) == "moderate"
    assert portion_flag(900) == "heavy"
    try:
        portion_flag(-1)
        assert False
    except ValueError:
        pass


def test_leftover_plan():
    assert leftover_plan(5, 3) is True
    assert leftover_plan(2, 3) is False
    assert leftover_plan(0, 0) is True
    try:
        leftover_plan(-1, 2)
        assert False
    except ValueError:
        pass
