# -*- coding: utf-8 -*-
"""اختبارات فحص الإيموجي (luna_emoji_free_check) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_emoji_free_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_emoji_free_check", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_marks_table_size(mod):
    assert len(mod.EMOJI_MARKS) == 10


def test_check_true_thumbs(mod):
    assert mod.contains_emoji("تم 👍") is True


def test_check_true_check_mark(mod):
    assert mod.contains_emoji("تم ✅") is True


def test_check_false_plain(mod):
    assert mod.contains_emoji("تم بحمد الله") is False


def test_check_false_arabic_punct(mod):
    assert mod.contains_emoji("سؤال؟ جواب!") is False


def test_check_empty(mod):
    assert mod.contains_emoji("") is False


def test_strip_removes_mark(mod):
    assert mod.strip_emoji("تم ✅ بحمد الله") == "تم  بحمد الله"


def test_strip_multiple(mod):
    assert mod.strip_emoji("👍أ🔥ب") == "أب"


def test_strip_nothing(mod):
    assert mod.strip_emoji("نص عادي") == "نص عادي"


def test_strip_keeps_arabic_and_punct(mod):
    assert mod.strip_emoji("مرحباً، كيف الحال؟") == "مرحباً، كيف الحال؟"


def test_strip_empty(mod):
    assert mod.strip_emoji("") == ""


def test_all_marks_detected(mod):
    for mark in mod.EMOJI_MARKS:
        assert mod.contains_emoji(mark) is True


def test_all_marks_stripped(mod):
    text = "أ".join(mod.EMOJI_MARKS)
    assert mod.strip_emoji(text) == "أ" * (len(mod.EMOJI_MARKS) - 1)


def test_reject_non_string_check(mod):
    with pytest.raises(mod.EmojiCheckError):
        mod.contains_emoji(None)


def test_reject_non_string_strip(mod):
    with pytest.raises(mod.EmojiCheckError):
        mod.strip_emoji(7)


def test_error_is_value_error(mod):
    assert issubclass(mod.EmojiCheckError, ValueError)
