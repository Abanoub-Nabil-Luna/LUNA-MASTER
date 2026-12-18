"""اختبارات luna_breakfast_ideas — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_breakfast_ideas import (
    MEAL_IDEAS,
    calories_band,
    ideas_under,
    protein_rank,
    quick_picks,
    total_breakfast,
)


def test_ideas_under():
    assert ideas_under(150) == []
    out = ideas_under(300)
    assert out == ["yogurt", "smoothie", "eggs", "toast"]
    assert ideas_under(0) == []
    try:
        ideas_under(-1)
        assert False
    except ValueError:
        pass


def test_total_breakfast():
    assert total_breakfast(["eggs", "toast"]) == 580
    assert total_breakfast([]) == 0
    try:
        total_breakfast(["pizza"])
        assert False
    except KeyError:
        pass


def test_protein_rank():
    assert protein_rank(["toast", "yogurt", "eggs"]) == ["yogurt", "eggs", "toast"]
    assert protein_rank([]) == []
    assert "smoothie" in MEAL_IDEAS


def test_calories_band():
    assert calories_band(250) == "light"
    assert calories_band(300) == "moderate"
    assert calories_band(450) == "moderate"
    assert calories_band(600) == "heavy"
    try:
        calories_band(-5)
        assert False
    except ValueError:
        pass


def test_quick_picks():
    assert quick_picks(300, 2) == ["yogurt", "smoothie"]
    assert len(quick_picks(300, 10)) == 4
    try:
        quick_picks(300, 0)
        assert False
    except ValueError:
        pass
