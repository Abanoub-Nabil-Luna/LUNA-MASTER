"""اختبارات luna_tea_benefits — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tea_benefits import (
    brew_temp_ok,
    caffeine_check,
    decaf_options,
    evening_teas,
    tea_info,
)


def test_tea_info():
    info = tea_info("green")
    assert info["caffeine"] == 30
    assert info["steep_min"] == 3
    try:
        tea_info("kombucha")
        assert False
    except KeyError:
        pass


def test_caffeine_check():
    result = caffeine_check("black", 8)
    assert result["mg"] == 376
    assert result["ok"] is True
    result = caffeine_check("black", 9)
    assert result["ok"] is False
    try:
        caffeine_check("oolong", 2)
        assert False
    except KeyError:
        pass


def test_brew_temp_ok():
    assert brew_temp_ok(80, "green") is True
    assert brew_temp_ok(90, "green") is False
    assert brew_temp_ok(100, "black") is True
    try:
        brew_temp_ok(80, "oolong")
        assert False
    except KeyError:
        pass


def test_decaf_options():
    assert decaf_options() == ["herbal"]


def test_evening_teas():
    assert evening_teas() == ["herbal"]
