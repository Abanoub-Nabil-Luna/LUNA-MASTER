"""اختبارات luna_leftover_rules — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_leftover_rules import (
    discard_report,
    max_fridge_days,
    reheat_temp_c,
    reheat_ways,
    still_good,
)


def test_max_fridge_days():
    assert max_fridge_days("soup") == 3
    assert max_fridge_days("pizza") == 4
    try:
        max_fridge_days("sushi")
        assert False
    except KeyError:
        pass


def test_still_good():
    assert still_good("soup", 2) is True
    assert still_good("soup", 3) is True
    assert still_good("soup", 4) is False
    try:
        still_good("soup", -1)
        assert False
    except ValueError:
        pass


def test_reheat_temp_c():
    assert reheat_temp_c() == 74.0


def test_reheat_ways():
    assert reheat_ways("pizza") == ["oven", "pan"]
    assert reheat_ways("soup") == ["stove", "microwave"]
    assert reheat_ways("cooked_veg") == ["microwave", "pan"]
    try:
        reheat_ways("candy")
        assert False
    except KeyError:
        pass


def test_discard_report():
    report = discard_report("pizza", 2)
    assert report == {"food": "pizza", "days": 2, "limit": 4, "status": "keep"}
    report = discard_report("soup", 5)
    assert report["status"] == "discard"
