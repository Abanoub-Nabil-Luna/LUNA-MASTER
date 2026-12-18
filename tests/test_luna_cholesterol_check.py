"""اختبارات luna_cholesterol_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cholesterol_check import (
    hdl_category,
    ldl_category,
    panel_summary,
    ratio,
    ratio_verdict,
)


def test_ldl_category():
    assert ldl_category(90) == "optimal"
    assert ldl_category(120) == "near_optimal"
    assert ldl_category(140) == "borderline_high"
    assert ldl_category(170) == "high"
    assert ldl_category(200) == "very_high"
    try:
        ldl_category(-5)
        assert False
    except ValueError:
        pass


def test_hdl_category():
    assert hdl_category(45, "male") == "ok"
    assert hdl_category(35, "male") == "low"
    assert hdl_category(65, "male") == "good"
    assert hdl_category(55, "female") == "ok"
    assert hdl_category(45, "female") == "low"
    try:
        hdl_category(50, "other")
        assert False
    except KeyError:
        pass


def test_ratio():
    assert ratio(200, 50) == 4.0
    assert ratio(180, 60) == 3.0
    try:
        ratio(200, 0)
        assert False
    except ValueError:
        pass


def test_ratio_verdict():
    assert ratio_verdict(3.0) == "good"
    assert ratio_verdict(4.0) == "moderate"
    assert ratio_verdict(5.5) == "high"
    try:
        ratio_verdict(0)
        assert False
    except ValueError:
        pass


def test_panel_summary():
    assert panel_summary(140, 45, 200, 180) == 2
    assert panel_summary(90, 60, 150, 100) == 0
    assert panel_summary(150, 30, 220, 200) == 3
