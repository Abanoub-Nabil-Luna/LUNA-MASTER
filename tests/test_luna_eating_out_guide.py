"""اختبارات luna_eating_out_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_eating_out_guide import (
    best_choice,
    combo_verdict,
    share_dish,
    swap_savings,
    worst_choice,
)


def test_best_choice():
    assert best_choice(400) == "salad"
    assert best_choice(200) is None
    assert best_choice(250) == "salad"
    try:
        best_choice(-1)
        assert False
    except ValueError:
        pass


def test_worst_choice():
    assert worst_choice() == "burger"


def test_swap_savings():
    assert swap_savings("burger", "grilled_chicken") == 400
    assert swap_savings("fries", "salad") == 130
    try:
        swap_savings("burger", "pizza")
        assert False
    except KeyError:
        pass


def test_combo_verdict():
    assert combo_verdict(500) == "reasonable"
    assert combo_verdict(800) == "indulgent"
    assert combo_verdict(1000) == "over"
    try:
        combo_verdict(-1)
        assert False
    except ValueError:
        pass


def test_share_dish():
    assert share_dish(800, 4) == 200.0
    assert share_dish(300, 2) == 150.0
    try:
        share_dish(800, 0)
        assert False
    except ValueError:
        pass
