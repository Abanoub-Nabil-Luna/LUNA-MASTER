# -*- coding: utf-8 -*-
"""اختبارات نص النسبة المئوية — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_ratio_percent_text.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_ratio_percent_text", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_point_forty_two(mod):
    assert mod.ratio_percent_text(0.42) == "42%"


def test_zero(mod):
    assert mod.ratio_percent_text(0) == "0%"


def test_one(mod):
    assert mod.ratio_percent_text(1) == "100%"


def test_point_nine_nine_nine_floors(mod):
    assert mod.ratio_percent_text(0.999) == "99%"


def test_half(mod):
    assert mod.ratio_percent_text(0.5) == "50%"


def test_ends_with_percent(mod):
    for r in (0, 0.25, 0.5, 0.75, 1):
        assert mod.ratio_percent_text(r).endswith("%")


def test_int_input_accepted(mod):
    assert mod.ratio_percent_text(0) == "0%"


def test_value_never_exceeds_hundred(mod):
    assert mod.ratio_percent_text(1.0) == "100%"


def test_reject_negative(mod):
    with pytest.raises(mod.RatioPercentError):
        mod.ratio_percent_text(-0.1)


def test_reject_above_one(mod):
    with pytest.raises(mod.RatioPercentError):
        mod.ratio_percent_text(1.1)


def test_reject_bool(mod):
    with pytest.raises(mod.RatioPercentError):
        mod.ratio_percent_text(True)


def test_reject_str(mod):
    with pytest.raises(mod.RatioPercentError):
        mod.ratio_percent_text("0.5")


def test_error_is_value_error(mod):
    assert issubclass(mod.RatioPercentError, ValueError)
