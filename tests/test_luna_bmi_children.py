"""اختبارات luna_bmi_children — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bmi_children import (
    REFERENCE,
    child_bmi,
    growth_gap,
    nearest_age,
    percentile_band,
)


def test_child_bmi():
    assert child_bmi(32, 1.3) == 18.9
    try:
        child_bmi(0, 1.3)
        assert False
    except ValueError:
        pass


def test_nearest_age():
    assert nearest_age(6) == 6
    assert nearest_age(7) == 6 or nearest_age(7) == 8
    assert nearest_age(15) == 14
    assert nearest_age(20) == 14
    try:
        nearest_age(0)
        assert False
    except ValueError:
        pass


def test_percentile_band():
    assert percentile_band(10, 14.0) == "below"
    assert percentile_band(10, 17.0) == "within"
    assert percentile_band(10, 21.0) == "above"
    assert 10 in REFERENCE


def test_growth_gap():
    gap = growth_gap(10, 19.0)
    assert gap == -1.0
    assert growth_gap(10, 21.5) == 1.5
    try:
        growth_gap(-1, 17.0)
        assert False
    except ValueError:
        pass
