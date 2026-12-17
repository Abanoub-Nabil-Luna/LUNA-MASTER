"""اختبارات luna_contrast_ratio — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_contrast_ratio import (
    accessible_pair,
    adjust_for_contrast,
    best_text_color,
    contrast_ratio,
    contrast_report,
    passes_aaa,
    passes_aa,
    relative_luminance,
    wcag_level,
)


def test_relative_luminance_bounds():
    assert relative_luminance("000000") == 0.0
    assert relative_luminance("FFFFFF") == 1.0


def test_contrast_ratio_black_white():
    assert contrast_ratio("000000", "FFFFFF") == 21.0


def test_contrast_ratio_same():
    assert contrast_ratio("808080", "808080") == 1.0


def test_contrast_ratio_symmetry():
    assert contrast_ratio("FF0000", "FFFFFF") == contrast_ratio("FFFFFF", "FF0000")


def test_wcag_level():
    assert wcag_level(7.5) == "AAA"
    assert wcag_level(5.0) == "AA"
    assert wcag_level(3.0) == "fail"
    assert wcag_level(3.5, large_text=True) == "AA"


def test_passes_aa():
    assert passes_aa("000000", "FFFFFF") is True
    assert passes_aa("777777", "888888") is False


def test_passes_aaa():
    assert passes_aaa("000000", "FFFFFF") is True
    assert passes_aaa("555555", "666666") is False


def test_best_text_color():
    assert best_text_color("000000") == "FFFFFF"
    assert best_text_color("FFFFFF") == "000000"


def test_accessible_pair():
    assert accessible_pair("000000") == "FFFFFF"
    assert accessible_pair("FFFFFF") == "000000"


def test_contrast_report():
    report = contrast_report("000000", "FFFFFF")
    assert report["ratio"] == 21.0
    assert report["normal_aaa"] is True
    assert report["level"] == "AAA"


def test_adjust_for_contrast_noop():
    assert adjust_for_contrast("000000", "FFFFFF") == "000000"


def test_adjust_for_contrast_improves():
    adjusted = adjust_for_contrast("888888", "888888", target=4.5)
    assert contrast_ratio(adjusted, "888888") >= 4.5
