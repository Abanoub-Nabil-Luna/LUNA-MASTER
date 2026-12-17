# -*- coding: utf-8 -*-
"""اختبارات قصّ التشكيل العربي (luna_tashkeel_stripper) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_tashkeel_stripper.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_tashkeel_stripper", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_strip_removes_harakat(mod):
    assert mod.strip_tashkeel("مُحَمَّد") == "محمد"


def test_strip_keeps_plain_arabic(mod):
    assert mod.strip_tashkeel("لونا") == "لونا"


def test_strip_keeps_spaces_and_digits(mod):
    assert mod.strip_tashkeel("سطر 12: نص عادي") == "سطر 12: نص عادي"


def test_strip_empty_is_empty(mod):
    assert mod.strip_tashkeel("") == ""


def test_strip_idempotent(mod):
    once = mod.strip_tashkeel("السَّلَامُ عَلَيْكُمْ")
    assert mod.strip_tashkeel(once) == once


def test_stats_consistent(mod):
    stats = mod.strip_stats("عَلَيْكُمْ")
    assert stats["before"] == len("عَلَيْكُمْ")
    assert stats["after"] == len("عليكم")
    assert stats["before"] - stats["after"] == stats["removed"]


def test_positions_match_removed_count(mod):
    result = mod.strip_positions("بِسْمِ")
    assert result["text"] == "بسم"
    assert len(result["positions"]) == mod.strip_stats("بِسْمِ")["removed"]
    assert result["positions"] == sorted(set(result["positions"]))


def test_has_tashkeel_true_and_false(mod):
    assert mod.has_tashkeel("كِتَاب") is True
    assert mod.has_tashkeel("كتاب") is False


def test_reject_int(mod):
    with pytest.raises(mod.TashkeelError):
        mod.strip_tashkeel(123)


def test_reject_none(mod):
    with pytest.raises(mod.TashkeelError):
        mod.has_tashkeel(None)


def test_reject_bytes(mod):
    with pytest.raises(mod.TashkeelError):
        mod.strip_stats(b"abc")


def test_error_is_value_error(mod):
    assert issubclass(mod.TashkeelError, ValueError)

