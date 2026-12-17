# -*- coding: utf-8 -*-
"""اختبارات لون نقطة الحالة (veio_status_dot_color_rules) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_status_dot_color_rules.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_status_dot_color_rules", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_map_size(mod):
    assert len(mod.STATUS_COLORS) == 5


def test_ok_green(mod):
    assert mod.color_for_status("ok") == "أخضر"


def test_warn_yellow(mod):
    assert mod.color_for_status("warn") == "أصفر"


def test_error_red(mod):
    assert mod.color_for_status("error") == "أحمر"


def test_off_gray(mod):
    assert mod.color_for_status("off") == "رمادي"


def test_busy_blue(mod):
    assert mod.color_for_status("busy") == "أزرق"


def test_case_insensitive(mod):
    assert mod.color_for_status("OK") == "أخضر"
    assert mod.color_for_status("Error") == "أحمر"


def test_whitespace_trimmed(mod):
    assert mod.color_for_status("  busy  ") == "أزرق"


def test_unknown_falls_back(mod):
    assert mod.color_for_status("mystery") == "رمادي"
    assert mod.color_for_status("mystery") == mod.FALLBACK_COLOR


def test_empty_falls_back(mod):
    assert mod.color_for_status("") == "رمادي"


def test_all_colors_arabic(mod):
    colors = set(mod.STATUS_COLORS.values())
    assert colors == {"أخضر", "أصفر", "أحمر", "رمادي", "أزرق"}


def test_reject_non_string(mod):
    with pytest.raises(mod.StatusDotError):
        mod.color_for_status(3)


def test_reject_none(mod):
    with pytest.raises(mod.StatusDotError):
        mod.color_for_status(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.StatusDotError, ValueError)
