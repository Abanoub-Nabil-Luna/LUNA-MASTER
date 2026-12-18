"""اختبارات luna_sodium_watch — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sodium_watch import (
    day_total,
    reduce_plan,
    salt_to_sodium,
    sodium_to_salt,
    verdict,
)


def test_salt_to_sodium():
    assert salt_to_sodium(1) == 400.0
    assert salt_to_sodium(0) == 0.0
    assert salt_to_sodium(2.5) == 1000.0
    try:
        salt_to_sodium(-1)
        assert False
    except ValueError:
        pass


def test_sodium_to_salt():
    assert sodium_to_salt(400) == 1.0
    assert sodium_to_salt(0) == 0.0
    try:
        sodium_to_salt(-100)
        assert False
    except ValueError:
        pass


def test_day_total():
    assert day_total([("bread", 300), ("cheese", 200)]) == 500.0
    assert day_total([]) == 0.0
    try:
        day_total([("x", -5)])
        assert False
    except ValueError:
        pass


def test_verdict():
    assert verdict(1000) == "low"
    assert verdict(2000) == "ok"
    assert verdict(2800) == "high"
    assert verdict(5000) == "very_high"
    try:
        verdict(-1)
        assert False
    except ValueError:
        pass


def test_reduce_plan():
    assert reduce_plan(2700) == 1.0
    assert reduce_plan(2000) == 0.0
    assert reduce_plan(0) == 0.0
