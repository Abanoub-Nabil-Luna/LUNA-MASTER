# -*- coding: utf-8 -*-
"""اختبارات تحذير قص الحدود — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_clip_limit_warning.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_clip_limit_warning", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_clamp_inside_unchanged(mod):
    assert mod.clamp_value(3, 0, 5) == 3


def test_clamp_above(mod):
    assert mod.clamp_value(7, 0, 5) == 5


def test_clamp_below(mod):
    assert mod.clamp_value(-1, 0, 5) == 0


def test_clamp_bounds_exact(mod):
    assert mod.clamp_value(0, 0, 5) == 0
    assert mod.clamp_value(5, 0, 5) == 5


def test_clamp_floats(mod):
    assert mod.clamp_value(2.5, 0, 2) == 2


def test_warning_inside(mod):
    assert mod.clip_warning(50, 0, 100) == "داخل الحد"


def test_warning_near_lower(mod):
    assert mod.clip_warning(2, 0, 100) == "قريب من الحد"


def test_warning_near_upper(mod):
    assert mod.clip_warning(98, 0, 100) == "قريب من الحد"


def test_warning_outside(mod):
    assert mod.clip_warning(150, 0, 100) == "خارج الحد"


def test_warning_outside_below(mod):
    assert mod.clip_warning(-5, 0, 100) == "خارج الحد"


def test_labels_exactly_three(mod):
    labels = set()
    for v in (-10, 0, 3, 50, 97, 100, 200):
        labels.add(mod.clip_warning(v, 0, 100))
    assert labels <= {"داخل الحد", "قريب من الحد", "خارج الحد"}


def test_reject_inverted_bounds(mod):
    with pytest.raises(mod.ClipLimitError):
        mod.clamp_value(3, 5, 0)


def test_reject_equal_bounds(mod):
    with pytest.raises(mod.ClipLimitError):
        mod.clip_warning(3, 5, 5)


def test_reject_bool_value(mod):
    with pytest.raises(mod.ClipLimitError):
        mod.clamp_value(True, 0, 5)


def test_reject_non_number(mod):
    with pytest.raises(mod.ClipLimitError):
        mod.clamp_value("3", 0, 5)


def test_error_is_value_error(mod):
    assert issubclass(mod.ClipLimitError, ValueError)
