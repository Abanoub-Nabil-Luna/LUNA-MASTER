# -*- coding: utf-8 -*-
"""اختبارات تلميح التباين (veio_theme_contrast_hint) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_theme_contrast_hint.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_theme_contrast_hint", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_levels_names(mod):
    assert mod.CONTRAST_LEVELS == ("ممتاز", "جيد", "مقبول", "ضعيف")


def test_excellent(mod):
    assert mod.contrast_hint(8.5) == "ممتاز"


def test_excellent_boundary(mod):
    assert mod.contrast_hint(7) == "ممتاز"


def test_good_boundary(mod):
    assert mod.contrast_hint(4.5) == "جيد"


def test_good_range(mod):
    assert mod.contrast_hint(5.2) == "جيد"


def test_acceptable_boundary(mod):
    assert mod.contrast_hint(3) == "مقبول"


def test_poor(mod):
    assert mod.contrast_hint(2.0) == "ضعيف"


def test_minimum_one(mod):
    assert mod.contrast_hint(1) == "ضعيف"


def test_result_from_levels_only(mod):
    for ratio in (1, 2, 3, 4.5, 7, 21):
        assert mod.contrast_hint(ratio) in mod.CONTRAST_LEVELS


def test_reject_below_one(mod):
    with pytest.raises(mod.ContrastHintError):
        mod.contrast_hint(0.5)


def test_message_mentions_minimum(mod):
    with pytest.raises(mod.ContrastHintError) as excinfo:
        mod.contrast_hint(0)
    assert "1" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.ContrastHintError):
        mod.contrast_hint(True)


def test_reject_non_number(mod):
    with pytest.raises(mod.ContrastHintError):
        mod.contrast_hint("4.5")


def test_error_is_value_error(mod):
    assert issubclass(mod.ContrastHintError, ValueError)
