"""اختبارات luna_injury_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_injury_check import (
    RED_FLAGS,
    can_train,
    flag_symptoms,
    rest_days,
    risk_level,
)


def test_flag_symptoms():
    flags = flag_symptoms(["sharp_pain", "mild_soreness"])
    assert flags == ["sharp_pain"]
    assert flag_symptoms([]) == []
    assert "swelling" in RED_FLAGS
    try:
        flag_symptoms("sharp_pain")
        assert False
    except TypeError:
        pass


def test_risk_level():
    assert risk_level([], 1) == "none"
    assert risk_level(["mild_soreness"], 3) == "low"
    assert risk_level(["sharp_pain"], 5) == "medium"
    assert risk_level(["sharp_pain", "swelling", "numbness"], 8) == "high"
    assert risk_level([], 10) == "high"
    try:
        risk_level([], 11)
        assert False
    except ValueError:
        pass


def test_rest_days():
    assert rest_days("none") == 0
    assert rest_days("low") == 1
    assert rest_days("medium") == 3
    assert rest_days("high") == 7
    try:
        rest_days("extreme")
        assert False
    except KeyError:
        pass


def test_can_train():
    assert can_train([], 2) is True
    assert can_train(["mild_soreness"], 3) is True
    assert can_train(["sharp_pain"], 5) is False
    assert can_train([], 8) is False
