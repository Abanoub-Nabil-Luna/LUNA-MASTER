# -*- coding: utf-8 -*-
"""اختبارات قواعد اختيار الخطوط — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_font_picker_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_font_picker_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def rules(mod):
    return mod.FontPickerRules()


def test_parse_normalizes_family(rules, mod):
    font = rules.parse("  Segoe   UI ", 12, 400)
    assert font.family == "segoe ui"
    assert font.size == 12
    assert isinstance(font, mod.FontSpec)


def test_parse_size_bounds(rules):
    for good in (8, 72, 16):
        rules.parse("tahoma", good)
    for bad in (7, 73, 0, -12, True, "عشرة", 12.5):
        with pytest.raises(mod.FontRulesError):
            rules.parse("tahoma", bad)


def test_parse_weight_multiples_of_100(rules):
    for good in (100, 400, 900):
        rules.parse("tahoma", 12, good)
    for bad in (150, 50, 950, 0, True, "عريض"):
        with pytest.raises(mod.FontRulesError):
            rules.parse("tahoma", 12, bad)


def test_parse_family_required(rules):
    for bad_family in ("", "   ", None, 42):
        with pytest.raises(mod.FontRulesError):
            rules.parse(bad_family, 12)


def test_evaluate_arabic_rejects_no_support(rules):
    font = rules.parse("consolas", 14)
    result = rules.evaluate(font, usage="arabic_text")
    assert result["status"] == "reject"
    assert "بلا دعم عربي" in result["reasons"][0]


def test_evaluate_partial_support_warns(rules):
    font = rules.parse("cascadia code", 14)
    result = rules.evaluate(font, usage="arabic_text")
    assert result["status"] == "warn"
    assert "جزئي" in result["reasons"][0]


def test_evaluate_small_arabic_size_warns(rules):
    font = rules.parse("tahoma", 8)
    result = rules.evaluate(font, usage="arabic_text")
    assert result["status"] == "warn"
    assert "صغير للعربية" in result["reasons"][0]


def test_evaluate_code_requires_mono(rules):
    font = rules.parse("arial", 12)
    result = rules.evaluate(font, usage="code")
    assert result["status"] == "warn"
    mono = rules.parse("consolas", 12)
    assert rules.evaluate(mono, usage="code")["status"] == "ok"


def test_evaluate_unknown_family_rejects(rules):
    font = rules.parse("lineage", 12)
    result = rules.evaluate(font)
    assert result["status"] == "reject"
    assert "غير معلنة" in result["reasons"][0]


def test_evaluate_usage_validation(rules, mod):
    font = rules.parse("tahoma", 12)
    with pytest.raises(mod.FontRulesError):
        rules.evaluate(font, usage="3d")


def test_candidates_filtered_by_usage(rules):
    code = rules.candidates(usage="code")
    assert all(item["mono"] for item in code)
    arabic = rules.candidates(usage="arabic_text")
    assert all(item["arabic"] != "none" for item in arabic)


def test_max_status_ordering(mod):
    assert mod.max_status("ok", "warn") == "warn"
    assert mod.max_status("warn", "ok") == "warn"
    assert mod.max_status("warn", "reject") == "reject"
    assert mod.max_status("reject", "ok") == "reject"
