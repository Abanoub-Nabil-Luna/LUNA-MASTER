# -*- coding: utf-8 -*-
"""اختبارات قواعد الجمع العربية — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_plural_rules_ar.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_plural_rules_ar", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def rules(mod):
    return mod.ArabicPluralRules()


def test_base_categories(rules):
    assert rules.categorize(0) == "zero"
    assert rules.categorize(1) == "one"
    assert rules.categorize(2) == "two"


def test_few_range_3_to_10(rules):
    for n in (3, 7, 10):
        assert rules.categorize(n) == "few"


def test_many_range_11_to_99(rules):
    for n in (11, 42, 99):
        assert rules.categorize(n) == "many"


def test_hundreds_are_other(rules):
    for n in (100, 101, 102, 110, 111, 199, 200):
        assert rules.categorize(n) == "other"


def test_remainder_rules(rules):
    # 103 ⇒ باقي 3 ⇒ قليل؛ 111 ⇒ باقي 11 ⇒ كثير؛ 202 ⇒ باقي 2 ⇒ آخر
    assert rules.categorize(103) == "few"
    assert rules.categorize(111) == "many"
    assert rules.categorize(202) == "other"


def test_negative_uses_absolute_remainder(rules):
    assert rules.categorize(-3) == "few"
    assert rules.categorize(-11) == "many"
    assert rules.categorize(-100) == "other"


def test_categorize_validation(rules):
    for bad in (1.5, True, False, "ثلاثة", None):
        with pytest.raises(mod.PluralError):
            rules.categorize(bad)


def test_labels_arabic(rules):
    assert rules.label("one") == "مفرد"
    assert rules.label("few") == "جمع قليل"
    assert rules.label("other") == "آخر"
    with pytest.raises(mod.PluralError):
        rules.label("dual")


def test_pluralize_substitution(rules):
    forms = {
        "zero": "لا رسائل",
        "one": "رسالة واحدة",
        "two": "رسالتان",
        "few": "{n} رسائل",
        "many": "{n} رسالة",
        "other": "{n} رسالة",
    }
    assert rules.pluralize(0, forms) == "لا رسائل"
    assert rules.pluralize(1, forms) == "رسالة واحدة"
    assert rules.pluralize(2, forms) == "رسالتان"
    assert rules.pluralize(5, forms) == "5 رسائل"
    assert rules.pluralize(42, forms) == "42 رسالة"


def test_pluralize_requires_all_categories(rules):
    incomplete = {"zero": "صفر", "one": "واحد"}
    with pytest.raises(mod.PluralError) as exc:
        rules.pluralize(1, incomplete)
    assert "غائبة" in str(exc.value)


def test_pluralize_form_validation(rules):
    forms = {key: "نص {n}" for key in mod.KEYS}
    forms["one"] = ""
    with pytest.raises(mod.PluralError):
        rules.pluralize(1, forms)
    with pytest.raises(mod.PluralError):
        rules.pluralize(1, "ليس قاموسًا")


def test_describe_shape(rules):
    result = rules.describe(7)
    assert result == {"number": 7, "category": "few", "label": "جمع قليل"}
