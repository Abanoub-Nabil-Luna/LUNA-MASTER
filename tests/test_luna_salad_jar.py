"""اختبارات luna_salad_jar — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_salad_jar import (
    jar_calories,
    keep_days,
    layers,
    validate_layers,
    week_pack,
)


def test_layers():
    assert layers()[0] == "dressing"
    assert layers()[-1] == "leafy"
    assert len(layers()) == 5


def test_validate_layers():
    assert validate_layers(["dressing", "protein", "leafy"]) is True
    assert validate_layers([]) is True
    try:
        validate_layers(["leafy", "dressing"])
        assert False
    except ValueError:
        pass


def test_keep_days():
    assert keep_days(True) == 4
    assert keep_days(False) == 5


def test_jar_calories():
    assert jar_calories({"dressing": 80, "leafy": 20}) == 100.0
    assert jar_calories({}) == 0.0
    try:
        jar_calories("x")
        assert False
    except ValueError:
        pass


def test_week_pack():
    pack = week_pack(["greek", "caesar"])
    assert pack == {"jars": 10, "days_each": 5}
    try:
        week_pack([])
        assert False
    except ValueError:
        pass
