"""اختبارات luna_omega3_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_omega3_foods import (
    fish_servings,
    omega3_g,
    source_class,
    weekly_progress,
    weekly_verdict,
)


def test_omega3_g():
    assert omega3_g("salmon", 100) == 2.3
    assert omega3_g("walnuts", 100) == 9.1
    assert omega3_g("chia", 0) == 0.0
    try:
        omega3_g("chips", 100)
        assert False
    except KeyError:
        pass


def test_weekly_progress():
    assert weekly_progress(3.5) == 50
    assert weekly_progress(8) == 100
    assert weekly_progress(0) == 0
    try:
        weekly_progress(-1)
        assert False
    except ValueError:
        pass


def test_fish_servings():
    out = fish_servings([("salmon", 200), ("walnuts", 100), ("sardines", 100)])
    assert out == 3.0
    assert fish_servings([]) == 0.0
    assert fish_servings([("chia", 100)]) == 0.0


def test_weekly_verdict():
    assert weekly_verdict(8) == "met"
    assert weekly_verdict(4) == "partial"
    assert weekly_verdict(1) == "low"
    try:
        weekly_verdict(-2)
        assert False
    except ValueError:
        pass


def test_source_class():
    assert source_class("mackerel") == "marine"
    assert source_class("flaxseed") == "plant"
    try:
        source_class("tuna_steak")
        assert False
    except KeyError:
        pass
