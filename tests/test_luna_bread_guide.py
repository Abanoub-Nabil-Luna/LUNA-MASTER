"""اختبارات luna_bread_guide — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bread_guide import (
    best_for_fiber,
    bread_info,
    fiber_intake,
    fiber_ranking,
    sandwich_calories,
)


def test_bread_info():
    info = bread_info("whole_wheat")
    assert info["fiber"] == 2.2
    assert info["calories"] == 81
    try:
        bread_info("baguette")
        assert False
    except KeyError:
        pass


def test_fiber_ranking():
    ranked = fiber_ranking()
    assert ranked[0] == "whole_wheat"
    assert ranked[-1] == "white"
    assert len(ranked) == 4


def test_best_for_fiber():
    assert best_for_fiber() == "whole_wheat"


def test_sandwich_calories():
    assert sandwich_calories("white") == 150
    assert sandwich_calories("rye", 3) == 249
    assert sandwich_calories("white", 0) == 0
    try:
        sandwich_calories("baguette")
        assert False
    except KeyError:
        pass


def test_fiber_intake():
    assert fiber_intake("whole_wheat", 2) == 4.4
    assert fiber_intake("white", 2) == 2.0
    try:
        fiber_intake("baguette", 2)
        assert False
    except KeyError:
        pass
