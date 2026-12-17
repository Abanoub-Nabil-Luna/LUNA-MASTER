# -*- coding: utf-8 -*-
"""اختبارات أسماء الفصول (luna_chapter_number_words) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_chapter_number_words.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_chapter_number_words", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_ordinals_table_size(mod):
    assert len(mod.CHAPTER_ORDINALS) == 12


def test_chapter_one(mod):
    assert mod.chapter_title(1) == "الفصل الأول"


def test_chapter_three(mod):
    assert mod.chapter_title(3) == "الفصل الثالث"


def test_chapter_ten(mod):
    assert mod.chapter_title(10) == "الفصل العاشر"


def test_chapter_twelve_compound(mod):
    assert mod.chapter_title(12) == "الفصل الثاني عشر"


def test_reject_zero(mod):
    with pytest.raises(mod.ChapterWordsError):
        mod.chapter_title(0)


def test_reject_thirteen(mod):
    with pytest.raises(mod.ChapterWordsError):
        mod.chapter_title(13)


def test_message_mentions_range(mod):
    with pytest.raises(mod.ChapterWordsError) as excinfo:
        mod.chapter_title(20)
    assert "1..12" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.ChapterWordsError):
        mod.chapter_title(True)


def test_index_from_title(mod):
    assert mod.chapter_index("الفصل الثالث") == 3


def test_index_roundtrip(mod):
    for number in mod.CHAPTER_ORDINALS:
        assert mod.chapter_index(mod.chapter_title(number)) == number


def test_index_non_chapter_none(mod):
    assert mod.chapter_index("المقدمة") is None


def test_index_bad_ordinal_none(mod):
    assert mod.chapter_index("الفصل الخامس عشر") is None


def test_index_strips(mod):
    assert mod.chapter_index("  الفصل الأول  ") == 1


def test_reject_non_string_index(mod):
    with pytest.raises(mod.ChapterWordsError):
        mod.chapter_index(5)


def test_error_is_value_error(mod):
    assert issubclass(mod.ChapterWordsError, ValueError)
