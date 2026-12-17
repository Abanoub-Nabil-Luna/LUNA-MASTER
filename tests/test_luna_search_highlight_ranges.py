# -*- coding: utf-8 -*-
"""اختبارات نطاقات تظليل البحث — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_search_highlight_ranges.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_search_highlight_ranges", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def finder(mod):
    return mod.SearchHighlightRanges()


def test_single_match(finder):
    result = finder.find("مرحبًا بالعالم", "عالم")
    assert result["ranges"] == [{"start": 9, "end": 13}]


def test_multiple_matches_ordered(finder):
    result = finder.find("أ-ب-أ-ب-أ", "أ")
    assert [r["start"] for r in result["ranges"]] == [0, 4, 8]


def test_non_overlapping_scan(finder):
    result = finder.find("aaaa", "aa")
    assert result["ranges"] == [{"start": 0, "end": 2}, {"start": 2, "end": 4}]


def test_case_insensitive(finder):
    result = finder.find("Hello HELLO hello", "hello", case_sensitive=False)
    assert len(result["ranges"]) == 3
    sensitive = finder.find("Hello HELLO hello", "hello")
    assert len(sensitive["ranges"]) == 1


def test_no_match_empty_ranges(finder):
    result = finder.find("نص لا يInclude الهدف", "غياب")
    assert result["ranges"] == []
    assert result["total"] == 0


def test_needle_longer_than_text(finder):
    result = finder.find("قصير", "نص-أطول-من-النص-بكل-تأكيد-هنا-زائد")
    assert result["ranges"] == []


def test_max_matches_drop_counted(mod):
    finder = mod.SearchHighlightRanges(max_matches=2)
    result = finder.find("أ أ أ أ", "أ")
    assert len(result["ranges"]) == 2
    assert result["dropped"] == 2
    assert result["total"] == 4


def test_validation(finder, mod):
    for bad_text in ("", None, 42):
        with pytest.raises(mod.HighlightError):
            finder.find(bad_text, "إبرة")
    for bad_needle in ("", "   ", None, 42, "س" * 101):
        with pytest.raises(mod.HighlightError):
            finder.find("نص", bad_needle)
    with pytest.raises(mod.HighlightError):
        finder.find("نص", "نص", case_sensitive="نعم")


def test_init_validation(mod):
    for bad in (0, 1001, True, "عشرة"):
        with pytest.raises(mod.HighlightError):
            mod.SearchHighlightRanges(max_matches=bad)


def test_arabic_prefix_matching(finder):
    result = finder.find("البيت البيتية البيت", "البيت")
    assert result["total"] == 3
    assert [r["start"] for r in result["ranges"]] == [0, 6, 13]
