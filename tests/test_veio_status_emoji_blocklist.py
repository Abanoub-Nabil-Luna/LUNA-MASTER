# -*- coding: utf-8 -*-
"""اختبارات قائمة حظر الحالة (veio_status_emoji_blocklist) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_status_emoji_blocklist.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_status_emoji_blocklist", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_blocklist_size(mod):
    assert len(mod.BLOCKED_EMOJI) == 10


def test_clean_text(mod):
    assert mod.is_clean("جاهز للعمل") is True


def test_blocked_rocket(mod):
    assert mod.is_clean("جاهز 🚀") is False


def test_blocked_bolt(mod):
    assert mod.is_clean("⚡ سريع") is False


def test_clean_empty(mod):
    assert mod.is_clean("") is True


def test_clean_arabic_punct(mod):
    assert mod.is_clean("تم، جاهز؟ نعم!") is True


def test_first_blocked_single(mod):
    assert mod.first_blocked("أ 🤖 ب") == "🤖"


def test_first_blocked_order(mod):
    assert mod.first_blocked("أ ⚡ ب 🚀") == "⚡"


def test_first_blocked_none(mod):
    assert mod.first_blocked("نظيف تمامًا") is None


def test_remove_blocked_simple(mod):
    assert mod.remove_blocked("جاهز 🚀 الآن") == "جاهز  الآن"


def test_remove_blocked_multiple(mod):
    assert mod.remove_blocked("🔥أ🔥ب") == "أب"


def test_remove_blocked_nothing(mod):
    assert mod.remove_blocked("نص نظيف") == "نص نظيف"


def test_remove_blocked_empty(mod):
    assert mod.remove_blocked("") == ""


def test_all_blocked_detected(mod):
    for mark in mod.BLOCKED_EMOJI:
        assert mod.is_clean(mark) is False
        assert mod.first_blocked(mark) == mark


def test_reject_non_string_clean(mod):
    with pytest.raises(mod.EmojiBlocklistError):
        mod.is_clean(None)


def test_reject_non_string_remove(mod):
    with pytest.raises(mod.EmojiBlocklistError):
        mod.remove_blocked(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.EmojiBlocklistError, ValueError)
