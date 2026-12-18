"""اختبارات luna_spice_rack — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_spice_rack import (
    blend_count,
    is_available,
    low_stock,
    refill_plan,
    substitute_for,
)


def test_is_available():
    rack = {"cumin": 1.0, "paprika": 0.0}
    assert is_available(rack, "cumin") is True
    assert is_available(rack, "paprika") is False
    assert is_available(rack, "saffron") is False
    try:
        is_available("rack", "cumin")
        assert False
    except ValueError:
        pass


def test_low_stock():
    rack = {"cumin": 0.4, "paprika": 0.1, "cinnamon": 1.0}
    assert low_stock(rack) == ["cumin", "paprika"]
    assert low_stock(rack, 0.2) == ["paprika"]
    assert low_stock({}) == []


def test_substitute_for():
    assert substitute_for("cumin") == ["caraway", "chili"]
    assert substitute_for("saffron") == []


def test_blend_count():
    rack = {"cumin": 1.0, "paprika": 0.0, "cinnamon": 0.2}
    assert blend_count(rack) == 2
    assert blend_count({}) == 0


def test_refill_plan():
    rack = {"cumin": 0.5, "paprika": 1.0, "cinnamon": 0.0}
    plan = refill_plan(rack, 1.0)
    assert plan == {"cumin": 0.5, "cinnamon": 1.0}
    assert refill_plan({}, 1.0) == {}
    try:
        refill_plan(rack, -1)
        assert False
    except ValueError:
        pass
