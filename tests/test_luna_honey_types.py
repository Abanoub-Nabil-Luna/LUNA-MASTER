"""اختبارات luna_honey_types — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_honey_types import (
    dark_honeys,
    honey_info,
    sweetness_ranking,
    swap_from_sugar,
    tsp_calories,
)


def test_honey_info():
    info = honey_info("sidr")
    assert info["sweetness"] == 9
    assert info["color"] == "dark"
    try:
        honey_info("maple")
        assert False
    except KeyError:
        pass


def test_sweetness_ranking():
    ranked = sweetness_ranking()
    assert ranked[0] == "sidr"
    assert len(ranked) == 4


def test_dark_honeys():
    assert dark_honeys() == ["manuka", "sidr"]


def test_tsp_calories():
    assert tsp_calories(2) == 42.0
    assert tsp_calories(0) == 0.0
    try:
        tsp_calories(-1)
        assert False
    except ValueError:
        pass


def test_swap_from_sugar():
    assert swap_from_sugar(2.2) == 2.0
    assert swap_from_sugar(0) == 0.0
    try:
        swap_from_sugar(-1)
        assert False
    except ValueError:
        pass
