"""اختبارات luna_bmi_calc — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bmi_calc import (
    bmi,
    bmi_category,
    bmi_delta,
    bmi_from_imperial,
    healthy_weight_range,
)


def test_bmi():
    assert bmi(70, 1.75) == 22.9
    try:
        bmi(0, 1.75)
        assert False
    except ValueError:
        pass
    try:
        bmi(70, 0)
        assert False
    except ValueError:
        pass


def test_category():
    assert bmi_category(17.0) == "underweight"
    assert bmi_category(22.0) == "normal"
    assert bmi_category(27.0) == "overweight"
    assert bmi_category(35.0) == "obese"


def test_range():
    low, high = healthy_weight_range(1.75)
    assert low == 56.7
    assert high == 76.3
    try:
        healthy_weight_range(0)
        assert False
    except ValueError:
        pass


def test_imperial():
    value = bmi_from_imperial(154.3, 69)
    assert 22.7 <= value <= 22.9


def test_delta():
    assert bmi_delta(25.0) == 3.0
    assert bmi_delta(20.0, 18.0) == 2.0

