# -*- coding: utf-8 -*-
"""اختبارات سقف الشارة (veio_badge_count_cap) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_badge_count_cap.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_badge_count_cap", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_zero_no_badge(mod):
    assert mod.format_badge(0) == ""


def test_small_counts_verbatim(mod):
    assert mod.format_badge(1) == "1"
    assert mod.format_badge(5) == "5"


def test_cap_boundary_inclusive(mod):
    assert mod.format_badge(99) == "99"
    assert mod.format_badge(100) == "99+"


def test_custom_cap(mod):
    assert mod.format_badge(10, 9) == "9+"
    assert mod.format_badge(9, 9) == "9"


def test_large_count_capped(mod):
    assert mod.format_badge(10_000) == "99+"


def test_levels_default(mod):
    assert mod.badge_level(0) == "none"
    assert mod.badge_level(1) == "info"
    assert mod.badge_level(9) == "info"
    assert mod.badge_level(10) == "warn"
    assert mod.badge_level(49) == "warn"
    assert mod.badge_level(50) == "error"


def test_levels_custom(mod):
    assert mod.badge_level(3, 2, 5) == "warn"
    assert mod.badge_level(5, 2, 5) == "error"


def test_reject_negative_count(mod):
    with pytest.raises(mod.BadgeCapError):
        mod.format_badge(-1)


def test_reject_cap_zero(mod):
    with pytest.raises(mod.BadgeCapError):
        mod.format_badge(5, 0)


def test_reject_bool_count(mod):
    with pytest.raises(mod.BadgeCapError):
        mod.format_badge(True)


def test_reject_warn_below_one(mod):
    with pytest.raises(mod.BadgeCapError):
        mod.badge_level(5, 0, 10)


def test_reject_error_not_above_warn(mod):
    with pytest.raises(mod.BadgeCapError):
        mod.badge_level(5, 10, 10)
    with pytest.raises(mod.BadgeCapError):
        mod.badge_level(5, 10, 5)


def test_reject_non_int(mod):
    with pytest.raises(mod.BadgeCapError):
        mod.format_badge("5")
    with pytest.raises(mod.BadgeCapError):
        mod.badge_level(1.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.BadgeCapError, ValueError)
