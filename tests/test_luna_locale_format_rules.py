# -*- coding: utf-8 -*-
"""اختبارات قواعد التنسيق المحلي — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_locale_format_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_locale_format_rules", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_arabic_rules_default_latin_digits(mod):
    rules = mod.locale_rules("ar")
    assert rules["direction"] == "rtl"
    assert rules["decimal"] == "." and rules["thousands"] == ","
    assert rules["digits"] == "latin" and rules["first_weekday"] == "السبت"


def test_arabic_native_digits(mod):
    rules = mod.locale_rules("ar", native_digits=True)
    assert rules["decimal"] == "٫" and rules["thousands"] == "٬"
    assert rules["digits"] == "arabic_indic"


def test_english_rules(mod):
    rules = mod.locale_rules("EN")
    assert rules["direction"] == "ltr" and rules["first_weekday"] == "Sunday"


def test_unsupported_language_rejected(mod):
    for bad in ("fr", "", "عربي", 42, None):
        with pytest.raises(mod.LocaleError):
            mod.locale_rules(bad)


def test_format_number_english(mod):
    assert mod.format_number_for_locale(1234567, "en") == "1,234,567"
    assert mod.format_number_for_locale(-9876543, "en") == "-9,876,543"


def test_format_number_arabic_latin_digits(mod):
    assert mod.format_number_for_locale(1234567, "ar") == "1,234,567"


def test_format_number_arabic_native(mod):
    out = mod.format_number_for_locale(1234, "ar", native_digits=True)
    assert out == "١٬٢٣٤"


def test_format_number_validation(mod):
    for bad in (1.5, "ألف", True, None):
        with pytest.raises(mod.LocaleError):
            mod.format_number_for_locale(bad, "en")
    with pytest.raises(mod.LocaleError):
        mod.format_number_for_locale(100, "fr")


def test_pick_message(mod):
    messages = {
        "ar": {"save": "حفظ"},
        "en": {"save": "Save"},
    }
    assert mod.pick_message("save", messages, "ar") == "حفظ"
    assert mod.pick_message("save", messages, "en") == "Save"
    with pytest.raises(mod.LocaleError):
        mod.pick_message("ghost", messages, "ar")
    with pytest.raises(mod.LocaleError):
        mod.pick_message("save", messages, "fr")
    with pytest.raises(mod.LocaleError):
        mod.pick_message("save", {"ar": "ليست خريطة"}, "ar")
