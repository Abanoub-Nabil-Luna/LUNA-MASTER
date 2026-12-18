"""اختبارات luna_hydration_bottle — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_hydration_bottle import (
    bottle_log,
    bottles_consumed,
    flavor_ideas,
    hydration_pace,
    refills_needed,
)


def test_refills_needed():
    assert refills_needed(2000, "medium") == 3
    assert refills_needed(2000, "small") == 4
    assert refills_needed(2000, "large") == 2
    try:
        refills_needed(2000, "jug")
        assert False
    except KeyError:
        pass
    try:
        refills_needed(0, "small")
        assert False
    except ValueError:
        pass


def test_bottles_consumed():
    assert bottles_consumed(3, "medium") == 2.25
    assert bottles_consumed(0, "large") == 0.0
    assert bottles_consumed(2, "small") == 1.0
    try:
        bottles_consumed(-1, "small")
        assert False
    except ValueError:
        pass


def test_hydration_pace():
    assert hydration_pace(4, 8) == "on_track"
    assert hydration_pace(2, 8) == "behind"
    assert hydration_pace(6, 4) == "on_track"
    try:
        hydration_pace(2, 8, 0)
        assert False
    except ValueError:
        pass


def test_flavor_ideas():
    ideas = flavor_ideas()
    assert "lemon_mint" in ideas
    assert len(ideas) == 4


def test_bottle_log():
    assert bottle_log([0, 90, 180]) == [90.0, 90.0]
    assert bottle_log([100]) == []
    assert bottle_log([]) == []
    try:
        bottle_log([100, 90])
        assert False
    except ValueError:
        pass
