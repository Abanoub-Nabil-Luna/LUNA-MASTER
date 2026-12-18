"""اختبارات luna_sugar_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sugar_check import (
    daily_limit,
    grams_to_teaspoons,
    item_share,
    over_limit,
    teaspoon_grams,
)


def test_daily_limit():
    assert daily_limit("male") == 36
    assert daily_limit("female") == 25
    try:
        daily_limit("other")
        assert False
    except KeyError:
        pass


def test_teaspoon_grams():
    assert teaspoon_grams(2) == 8.0
    assert teaspoon_grams(0) == 0.0
    assert teaspoon_grams(1.5) == 6.0
    try:
        teaspoon_grams(-1)
        assert False
    except ValueError:
        pass


def test_grams_to_teaspoons():
    assert grams_to_teaspoons(8) == 2.0
    assert grams_to_teaspoons(0) == 0.0
    assert grams_to_teaspoons(10) == 2.5
    try:
        grams_to_teaspoons(-4)
        assert False
    except ValueError:
        pass


def test_over_limit():
    assert over_limit(40, "male") == 4.0
    assert over_limit(30, "male") == 0.0
    assert over_limit(0, "female") == 0.0
    try:
        over_limit(-1, "male")
        assert False
    except ValueError:
        pass


def test_item_share():
    assert item_share(18, "male") == 50
    assert item_share(50, "male") == 100
    assert item_share(0, "female") == 0
    try:
        item_share(-2, "male")
        assert False
    except ValueError:
        pass
