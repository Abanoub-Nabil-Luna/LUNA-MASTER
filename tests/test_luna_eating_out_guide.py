"""اختبارات luna_eating_out_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_eating_out_guide import (
    adjusted_calories,
    meal_swap,
    menu_ranking,
    method_verdict,
    weekly_eating_out,
)


def test_method_verdict():
    assert method_verdict("grilled") == "best"
    assert method_verdict("deep_fried") == "avoid"
    try:
        method_verdict("steamed")
        assert False
    except KeyError:
        pass


def test_adjusted_calories():
    assert adjusted_calories(200, "grilled") == 200.0
    assert adjusted_calories(200, "deep_fried") == 380.0
    assert adjusted_calories(0, "fried") == 0.0
    try:
        adjusted_calories(-1, "grilled")
        assert False
    except ValueError:
        pass


def test_menu_ranking():
    assert menu_ranking(["fried", "grilled"]) == ["grilled", "fried"]
    assert menu_ranking(["grilled"]) == ["grilled"]
    try:
        menu_ranking([])
        assert False
    except ValueError:
        pass


def test_meal_swap():
    assert meal_swap(200, "deep_fried", "grilled") == 180.0
    assert meal_swap(200, "grilled", "grilled") == 0.0
    try:
        meal_swap(200, "steamed", "grilled")
        assert False
    except KeyError:
        pass


def test_weekly_eating_out():
    result = weekly_eating_out(2, 800, 2000)
    assert result["total"] == 1600.0
    assert result["vs_target_pct"] == 11.4
    try:
        weekly_eating_out(2, 800, 0)
        assert False
    except ValueError:
        pass
