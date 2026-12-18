"""اختبارات luna_bmi_calculator — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bmi_calculator import (
    bmi,
    bmi_trend,
    classify,
    healthy_weight_range,
    weight_to_lose,
)


def test_bmi():
    assert bmi(70, 1.75) == 22.9
    assert bmi(50, 1.75) == 16.3
    try:
        bmi(0, 1.75)
        assert False
    except ValueError:
        pass


def test_classify():
    assert classify(17) == "underweight"
    assert classify(22) == "normal"
    assert classify(27) == "overweight"
    assert classify(35) == "obese"
    try:
        classify(0)
        assert False
    except ValueError:
        pass


def test_healthy_weight_range():
    low, high = healthy_weight_range(1.75)
    assert low == 56.7
    assert high == 76.3


def test_weight_to_lose():
    assert weight_to_lose(80, 1.75) == 3.7
    assert weight_to_lose(60, 1.75) == 0.0


def test_bmi_trend():
    assert bmi_trend([22, 23, 24]) == "up"
    assert bmi_trend([24, 23, 22]) == "down"
    assert bmi_trend([22, 22]) == "flat"
    try:
        bmi_trend([22])
        assert False
    except ValueError:
        pass
