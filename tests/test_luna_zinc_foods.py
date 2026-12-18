"""اختبارات luna_zinc_foods — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_zinc_foods import (
    immunity_meal,
    serving_target,
    source_type,
    variety_score,
    zinc_mg,
)


def test_zinc_mg():
    assert zinc_mg("oysters", 100) == 39.0
    assert zinc_mg("beef", 100) == 4.8
    assert zinc_mg("beef", 0) == 0.0
    try:
        zinc_mg("chips", 100)
        assert False
    except KeyError:
        pass


def test_serving_target():
    out = serving_target("pumpkin_seeds")
    assert out == round(11 / 7.8 * 100, 1)
    assert serving_target("oysters") == 28.2
    try:
        serving_target("sushi")
        assert False
    except KeyError:
        pass


def test_immunity_meal():
    total = immunity_meal([("beef", 100), ("chickpeas", 100)])
    assert total == 7.5
    assert immunity_meal([]) == 0.0


def test_source_type():
    assert source_type("beef") == "animal"
    assert source_type("cashews") == "plant"
    assert source_type("yogurt") == "animal"
    try:
        source_type("toffee")
        assert False
    except KeyError:
        pass


def test_variety_score():
    assert variety_score([("beef", 100), ("cashews", 50)]) == 2
    assert variety_score([("beef", 100), ("yogurt", 100)]) == 1
    assert variety_score([]) == 0
