"""اختبارات luna_sugar_substitutes — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_sugar_substitutes import (
    calories_saved,
    equivalent_amount,
    sweetness_ratio,
    swap_advice,
    zero_calorie_options,
)


def test_sweetness_ratio():
    assert sweetness_ratio("stevia") == 200.0
    assert sweetness_ratio("erythritol") == 0.7
    try:
        sweetness_ratio("aspartame")
        assert False
    except KeyError:
        pass


def test_equivalent_amount():
    assert equivalent_amount(2, "stevia") == 0.01
    assert equivalent_amount(2, "honey") == 1.82
    assert equivalent_amount(0, "stevia") == 0.0
    try:
        equivalent_amount(-1, "stevia")
        assert False
    except ValueError:
        pass


def test_calories_saved():
    assert calories_saved(2, "stevia") == 32.0
    assert calories_saved(2, "honey") == -10.0
    assert calories_saved(0, "maple") == 0.0
    try:
        calories_saved(2, "saccharin")
        assert False
    except KeyError:
        pass


def test_zero_calorie_options():
    out = zero_calorie_options()
    assert "stevia" in out and "erythritol" in out
    assert "honey" not in out
    assert out == sorted(out)


def test_swap_advice():
    assert swap_advice(5) == "ok_keep"
    assert swap_advice(10) == "half_swap"
    assert swap_advice(20) == "full_swap"
    try:
        swap_advice(-1)
        assert False
    except ValueError:
        pass
