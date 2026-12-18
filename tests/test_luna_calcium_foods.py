"""اختبارات luna_calcium_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_calcium_foods import (
    bone_day_plan,
    calcium_mg,
    coverage,
    dairy_free_sources,
    glass_milk_equivalent,
)


def test_calcium_mg():
    assert calcium_mg("milk", 100) == 125.0
    assert calcium_mg("cheese", 100) == 721.0
    assert calcium_mg("kale", 0) == 0.0
    try:
        calcium_mg("cola", 100)
        assert False
    except KeyError:
        pass


def test_dairy_free_sources():
    out = dairy_free_sources()
    assert "kale" in out and "tofu_calcium_set" in out
    assert "milk" not in out and "cheese" not in out
    assert out == sorted(out)


def test_bone_day_plan():
    total = bone_day_plan([("milk", 240), ("kale", 100)])
    assert total == round(125 * 2.4 + 150, 1)
    assert bone_day_plan([]) == 0.0


def test_coverage():
    out = coverage([("cheese", 100)])
    assert out == 72
    assert coverage([]) == 0
    assert coverage([("cheese", 200)]) == 100


def test_glass_milk_equivalent():
    out = glass_milk_equivalent(calcium_mg("milk", 240))
    assert out == 1.0
    assert glass_milk_equivalent(0) == 0.0
    try:
        glass_milk_equivalent(-5)
        assert False
    except ValueError:
        pass
