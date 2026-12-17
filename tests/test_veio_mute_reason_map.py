# -*- coding: utf-8 -*-
"""اختبارات خريطة الكتم (veio_mute_reason_map) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_mute_reason_map.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_mute_reason_map", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_reasons_count(mod):
    assert len(mod.MUTE_REASONS) == 5


def test_mic_denied(mod):
    assert "الميكروفون" in mod.mute_reason_text("mic_denied")


def test_storage_full(mod):
    assert "مساحة" in mod.mute_reason_text("storage_full")


def test_battery_low(mod):
    assert "البطارية" in mod.mute_reason_text("battery_low")


def test_user_request(mod):
    assert "بطلبك" in mod.mute_reason_text("user_request")


def test_focus_mode(mod):
    assert "التركيز" in mod.mute_reason_text("focus_mode")


def test_case_insensitive(mod):
    assert mod.mute_reason_text("MIC_DENIED") == mod.mute_reason_text("mic_denied")


def test_whitespace_trimmed(mod):
    assert mod.mute_reason_text("  focus_mode  ") == mod.mute_reason_text("focus_mode")


def test_unknown_falls_back(mod):
    assert mod.mute_reason_text("mystery") == "سبب غير محدد"
    assert mod.mute_reason_text("mystery") == mod.FALLBACK_REASON


def test_empty_falls_back(mod):
    assert mod.mute_reason_text("") == mod.FALLBACK_REASON


def test_all_texts_arabic_sentences(mod):
    for text in mod.MUTE_REASONS.values():
        assert text.endswith(".")


def test_reject_non_string(mod):
    with pytest.raises(mod.MuteReasonError):
        mod.mute_reason_text(3)


def test_reject_none(mod):
    with pytest.raises(mod.MuteReasonError):
        mod.mute_reason_text(None)


def test_error_is_value_error(mod):
    assert issubclass(mod.MuteReasonError, ValueError)
