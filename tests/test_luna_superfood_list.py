"""اختبارات luna_superfood_list — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_superfood_list import (
    density,
    plate_mix,
    tier,
    top_foods,
    upgrade_suggestion,
)


def test_density():
    assert density("kale") == 100.0
    assert density("eggs") == 78.0
    try:
        density("pizza")
        assert False
    except KeyError:
        pass


def test_tier():
    assert tier(95) == "elite"
    assert tier(80) == "high"
    assert tier(65) == "good"
    try:
        tier(150)
        assert False
    except ValueError:
        pass


def test_top_foods():
    assert top_foods(1) == ["kale"]
    assert len(top_foods()) == 3
    try:
        top_foods(0)
        assert False
    except ValueError:
        pass


def test_plate_mix():
    mix = plate_mix(["kale", "eggs"])
    assert mix["average"] == 89.0
    assert mix["best"] == 100.0
    try:
        plate_mix([])
        assert False
    except ValueError:
        pass


def test_upgrade_suggestion():
    assert upgrade_suggestion("eggs") == "quinoa"
    assert upgrade_suggestion("kale") == "already_best"
    try:
        upgrade_suggestion("pizza")
        assert False
    except KeyError:
        pass
