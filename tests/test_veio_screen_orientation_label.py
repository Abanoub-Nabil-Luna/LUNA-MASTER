# -*- coding: utf-8 -*-
"""اختبارات وسم اتجاه الشاشة (veio_screen_orientation_label) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_screen_orientation_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_screen_orientation_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_orientations_names(mod):
    assert mod.ORIENTATIONS == ("أفقي", "رأسي", "مربع")


def test_landscape_hd(mod):
    assert mod.orientation_label(1920, 1080) == "أفقي"


def test_portrait_hd(mod):
    assert mod.orientation_label(1080, 1920) == "رأسي"


def test_square(mod):
    assert mod.orientation_label(500, 500) == "مربع"


def test_one_pixel_difference(mod):
    assert mod.orientation_label(101, 100) == "أفقي"
    assert mod.orientation_label(100, 101) == "رأسي"


def test_small_square(mod):
    assert mod.orientation_label(1, 1) == "مربع"


def test_result_from_names_only(mod):
    for pair in ((1920, 1080), (1080, 1920), (500, 500), (7, 9)):
        assert mod.orientation_label(*pair) in mod.ORIENTATIONS


def test_reject_zero_width(mod):
    with pytest.raises(mod.OrientationError):
        mod.orientation_label(0, 500)


def test_reject_zero_height(mod):
    with pytest.raises(mod.OrientationError):
        mod.orientation_label(500, 0)


def test_reject_negative(mod):
    with pytest.raises(mod.OrientationError):
        mod.orientation_label(-1920, 1080)


def test_message_mentions_positive(mod):
    with pytest.raises(mod.OrientationError) as excinfo:
        mod.orientation_label(0, 0)
    assert "موجب" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.OrientationError):
        mod.orientation_label(True, 500)


def test_reject_non_int(mod):
    with pytest.raises(mod.OrientationError):
        mod.orientation_label("1920", 1080)


def test_error_is_value_error(mod):
    assert issubclass(mod.OrientationError, ValueError)
