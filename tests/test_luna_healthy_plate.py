"""اختبارات luna_healthy_plate — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_healthy_plate import (
    PLATE_RULES,
    advice,
    build_plate,
    missing_group,
    plate_score,
    validate_portions,
)


def test_rules():
    assert abs(sum(PLATE_RULES.values()) - 1.0) < 1e-9


def test_validate_portions():
    assert validate_portions({"vegetables": 0.5, "protein": 0.25, "carbs": 0.25}) == 1.0
    try:
        validate_portions({})
        assert False
    except ValueError:
        pass
    try:
        validate_portions({"vegetables": 0.0, "protein": 0.0})
        assert False
    except ValueError:
        pass


def test_build_plate():
    plate = build_plate(800)
    assert plate["vegetables"] == 400.0
    assert plate["protein"] == 200.0
    assert plate["carbs"] == 200.0
    try:
        build_plate(0)
        assert False
    except ValueError:
        pass


def test_missing_group():
    assert missing_group({"vegetables": 0.5}) == ["carbs", "protein"]
    assert missing_group({"vegetables": 1, "protein": 1, "carbs": 1}) == []
    try:
        missing_group("x")
        assert False
    except ValueError:
        pass


def test_plate_score():
    perfect = plate_score({"vegetables": 0.5, "protein": 0.25, "carbs": 0.25})
    assert perfect == 100.0
    assert plate_score({}) == 0.0
    low = plate_score({"vegetables": 1.0})
    assert 0.0 < low < 100.0


def test_advice():
    assert advice({"vegetables": 0.5}) == "add_carbs"
    assert advice({"vegetables": 1, "protein": 1, "carbs": 1}) == "balanced"
