"""اختبارات luna_salt_intake — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_salt_intake import (
    daily_status,
    reduce_tip,
    salt_from_sodium,
    sodium_from_salt,
    sodium_sources,
)


def test_sodium_from_salt():
    assert sodium_from_salt(1) == 393.0
    assert sodium_from_salt(0) == 0.0
    try:
        sodium_from_salt(-1)
        assert False
    except ValueError:
        pass


def test_salt_from_sodium():
    assert salt_from_sodium(393) == 1.0
    assert salt_from_sodium(0) == 0.0
    try:
        salt_from_sodium(-5)
        assert False
    except ValueError:
        pass


def test_daily_status():
    status = daily_status(2300)
    assert status["pct"] == 100.0
    assert status["status"] == "ok"
    status = daily_status(3500)
    assert status["status"] == "high"
    status = daily_status(5000)
    assert status["status"] == "very_high"


def test_sodium_sources():
    items = {"chips": 300, "soup": 800, "bread": 150}
    assert sodium_sources(items) == ["soup", "chips", "bread"]
    try:
        sodium_sources({})
        assert False
    except ValueError:
        pass


def test_reduce_tip():
    assert reduce_tip(2000) == "keep_going"
    tip = reduce_tip(2393)
    assert tip == "cut_0.1g_salt"
    try:
        reduce_tip(-1)
        assert False
    except ValueError:
        pass
