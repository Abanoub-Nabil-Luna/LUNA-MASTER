"""اختبارات luna_soup_bases — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_soup_bases import (
    base_calories,
    batch_liters,
    salt_check,
    soup_verdict,
    thicken,
)


def test_base_calories():
    assert base_calories("broth") == 10
    assert base_calories("cream", 2) == 400
    try:
        base_calories("juice")
        assert False
    except KeyError:
        pass
    try:
        base_calories("broth", 0)
        assert False
    except ValueError:
        pass


def test_thicken():
    assert thicken(1000, "cornstarch", 20) == 1008.0
    assert thicken(1000, "flour", 0) == 1000.0
    try:
        thicken(1000, "tapioca", 10)
        assert False
    except KeyError:
        pass


def test_soup_verdict():
    assert soup_verdict(100) == "light"
    assert soup_verdict(250) == "moderate"
    assert soup_verdict(400) == "rich"
    try:
        soup_verdict(-5)
        assert False
    except ValueError:
        pass


def test_batch_liters():
    assert batch_liters(10) == 4.0
    assert batch_liters(0) == 0.0
    assert batch_liters(5, 0.5) == 2.5
    try:
        batch_liters(5, 0)
        assert False
    except ValueError:
        pass


def test_salt_check():
    assert salt_check(2, 2) == "ok"
    assert salt_check(3, 2) == "too_salty"
    assert salt_check(0.5, 2) == "bland"
    try:
        salt_check(1, 0)
        assert False
    except ValueError:
        pass
