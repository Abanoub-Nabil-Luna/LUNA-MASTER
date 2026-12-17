# -*- coding: utf-8 -*-
"""اختبارات تسمية الأجهزة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_device_naming import (
    DeviceNamingError,
    clean_model_name,
    is_valid_display_name,
    suggest_name,
    unique_names,
)


def test_clean():
    assert clean_model_name("  Pixel   8-Pro!!  ") == "Pixel 8-Pro"
    assert clean_model_name(None) == ""
    assert clean_model_name(" Samsung Galaxy S24 ") == "Samsung Galaxy S24"
    assert len(clean_model_name("ط" * 100)) == 40
    assert clean_model_name("<script>") == "script"


def test_suggest():
    assert suggest_name("جهازي", []) == "جهازي"
    assert suggest_name("جهازي", ["جهازي"]) == "جهازي - 2"
    assert suggest_name("جهازي", ["جهازي", "جهازي - 2"]) == "جهازي - 3"
    with pytest.raises(DeviceNamingError):
        suggest_name("   ", [])
    with pytest.raises(DeviceNamingError):
        suggest_name("!!!", [])


def test_valid_display():
    assert is_valid_display_name("هاتف أحمد") is True
    assert is_valid_display_name("ab") is True
    assert is_valid_display_name("a") is False       # قصير
    assert is_valid_display_name("12345") is False   # أرقام فقط
    assert is_valid_display_name("") is False
    assert is_valid_display_name(None) is False
    assert is_valid_display_name(42) is False


def test_duplicates():
    assert unique_names(["أ", "ب", "ج"]) is None
    assert unique_names(["أ", "ب", "أ"]) == "أ"
    assert unique_names(["x", "X"]) == "x"  # تجاهل حالة الأحرف
    assert unique_names([]) is None
