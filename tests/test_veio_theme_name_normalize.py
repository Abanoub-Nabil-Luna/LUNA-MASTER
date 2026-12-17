# -*- coding: utf-8 -*-
"""اختبارات توحيد اسم الثيم — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_theme_name_normalize.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_theme_name_normalize", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_three_canonical(mod):
    assert mod.CANONICAL_THEMES == ("dark", "light", "system")


def test_dark_arabic(mod):
    assert mod.normalize_theme_name("داكن") == "dark"


def test_dark_english_mixed_case(mod):
    assert mod.normalize_theme_name("Dark") == "dark"


def test_dark_with_spaces(mod):
    assert mod.normalize_theme_name("  DARK  ") == "dark"


def test_light_arabic(mod):
    assert mod.normalize_theme_name("فاتح") == "light"


def test_system_arabic(mod):
    assert mod.normalize_theme_name("النظام") == "system"


def test_dark_mode_synonym(mod):
    assert mod.normalize_theme_name("dark_mode") == "dark"


def test_result_canonical_only(mod):
    for name in ("داكن", "فاتح", "النظام", "dark", "light", "system"):
        assert mod.normalize_theme_name(name) in mod.CANONICAL_THEMES


def test_reject_unknown(mod):
    with pytest.raises(mod.ThemeNameError):
        mod.normalize_theme_name("بنفسجي")


def test_unknown_message_has_name(mod):
    with pytest.raises(mod.ThemeNameError) as excinfo:
        mod.normalize_theme_name("بنفسجي")
    assert "بنفسجي" in str(excinfo.value)


def test_reject_empty(mod):
    with pytest.raises(mod.ThemeNameError):
        mod.normalize_theme_name("")


def test_reject_spaces_only(mod):
    with pytest.raises(mod.ThemeNameError):
        mod.normalize_theme_name("   ")


def test_reject_non_str(mod):
    with pytest.raises(mod.ThemeNameError):
        mod.normalize_theme_name(7)


def test_error_is_value_error(mod):
    assert issubclass(mod.ThemeNameError, ValueError)
