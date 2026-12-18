"""اختبارات luna_diet_myths — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_diet_myths import (
    busted,
    explain,
    facts,
    is_myth,
    myth_count,
)


def test_is_myth():
    assert is_myth("carbs_after_8") is True
    assert is_myth("water_before_meals") is False
    assert is_myth("detox_teas") is True
    try:
        is_myth("moon_diet")
        assert False
    except KeyError:
        pass


def test_myth_count():
    assert myth_count() == 4


def test_explain():
    assert explain("carbs_after_8") == "المهم إجمالي السعرات لا توقيتها"
    try:
        explain("unknown")
        assert False
    except KeyError:
        pass


def test_busted():
    out = busted(["carbs_after_8", "water_before_meals", "detox_teas"])
    assert out == ["carbs_after_8", "detox_teas"]
    assert busted([]) == []
    try:
        busted(["fake"])
        assert False
    except KeyError:
        pass


def test_facts():
    out = facts()
    assert len(out) == 4
    assert all(isinstance(item, str) and item for item in out)
