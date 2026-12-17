"""اختبارات luna_pantry_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_pantry_check import Pantry


def test_add_take():
    pantry = Pantry()
    pantry.add("rice", 1000)
    pantry.take("rice", 400)
    assert pantry.stock == {"rice": 600.0}
    pantry.take("rice", 600)
    assert pantry.stock == {}


def test_take_errors():
    pantry = Pantry()
    try:
        pantry.take("ghost", 1)
        assert False
    except KeyError:
        pass
    pantry.add("sugar", 100)
    try:
        pantry.take("sugar", 200)
        assert False
    except ValueError:
        pass


def test_has_enough():
    pantry = Pantry()
    pantry.add("oil", 500)
    assert pantry.has_enough("oil", 400) is True
    assert pantry.has_enough("oil", 600) is False
    assert pantry.has_enough("water", 1) is False


def test_low_stock():
    pantry = Pantry()
    pantry.add("salt", 50)
    pantry.add("pepper", 200)
    assert pantry.low_stock(100) == ["salt"]
    assert pantry.low_stock(1000) == ["pepper", "salt"]


def test_can_cook():
    pantry = Pantry()
    pantry.add("rice", 500)
    pantry.add("lentils", 300)
    ok, missing = pantry.can_cook({"rice": 400, "lentils": 500})
    assert ok is False
    assert missing == ["lentils"]
    ok, missing = pantry.can_cook({"rice": 400, "lentils": 200})
    assert ok is True
    assert missing == []
