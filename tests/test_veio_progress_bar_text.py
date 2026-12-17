# -*- coding: utf-8 -*-
"""اختبارات شريط التقدم (veio_progress_bar_text) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_progress_bar_text.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_progress_bar_text", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_half_bar(mod):
    assert mod.render_bar(0.5, 10) == "[#####-----]"


def test_empty_bar(mod):
    assert mod.render_bar(0, 6) == "[------]"


def test_full_bar(mod):
    assert mod.render_bar(1, 6) == "[######]"


def test_quarter_bar(mod):
    assert mod.render_bar(0.25, 4) == "[#---]"


def test_int_fraction_treated_exact(mod):
    assert mod.render_bar(0, 4) == "[----]"
    assert mod.render_bar(1, 4) == "[####]"


def test_bar_length_is_width_plus_two(mod):
    assert len(mod.render_bar(0.37, 20)) == 22


def test_custom_marks(mod):
    assert mod.render_bar(0.5, 4, "=", " ") == "[==  ]"


def test_label_percent(mod):
    assert mod.render_with_label(0.45, 4) == "[#---] 45%"


def test_label_bounds(mod):
    assert mod.render_with_label(0, 4).endswith(" 0%")
    assert mod.render_with_label(1, 4).endswith(" 100%")


def test_deterministic_output(mod):
    first = mod.render_bar(0.63, 15)
    second = mod.render_bar(0.63, 15)
    assert first == second


def test_reject_over_one(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(1.5, 10)


def test_reject_negative(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(-0.1, 10)


def test_reject_bool_fraction(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(True, 10)


def test_reject_narrow_width(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(0.5, 3)


def test_reject_huge_width(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(0.5, 101)


def test_reject_same_marks(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(0.5, 10, "#", "#")


def test_reject_multichar_mark(mod):
    with pytest.raises(mod.ProgressBarError):
        mod.render_bar(0.5, 10, "##", "-")


def test_error_is_value_error(mod):
    assert issubclass(mod.ProgressBarError, ValueError)
