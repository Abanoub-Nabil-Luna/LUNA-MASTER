# -*- coding: utf-8 -*-
"""اختبارات وسم سرعة الإيقاع — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_tempo_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_tempo_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_four_labels(mod):
    assert mod.TEMPO_LABELS == ("بطيء", "معتدل", "سريع", "سريع جدًا")


def test_sixty_slow(mod):
    assert mod.tempo_label(60) == "بطيء"


def test_seventy_nine_slow(mod):
    assert mod.tempo_label(79) == "بطيء"


def test_eighty_moderate(mod):
    assert mod.tempo_label(80) == "معتدل"


def test_one_twenty_fast(mod):
    assert mod.tempo_label(120) == "سريع"


def test_one_fifty_nine_fast(mod):
    assert mod.tempo_label(159) == "سريع"


def test_one_sixty_very_fast(mod):
    assert mod.tempo_label(160) == "سريع جدًا"


def test_two_hundred_very_fast(mod):
    assert mod.tempo_label(200) == "سريع جدًا"


def test_result_from_labels_only(mod):
    for bpm in (30, 60, 90, 110, 130, 170, 240):
        assert mod.tempo_label(bpm) in mod.TEMPO_LABELS


def test_reject_zero(mod):
    with pytest.raises(mod.TempoLabelError):
        mod.tempo_label(0)


def test_reject_negative(mod):
    with pytest.raises(mod.TempoLabelError):
        mod.tempo_label(-10)


def test_reject_bool(mod):
    with pytest.raises(mod.TempoLabelError):
        mod.tempo_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.TempoLabelError):
        mod.tempo_label(99.5)


def test_error_is_value_error(mod):
    assert issubclass(mod.TempoLabelError, ValueError)
