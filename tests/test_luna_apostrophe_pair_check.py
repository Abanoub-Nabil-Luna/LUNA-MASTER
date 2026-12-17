# -*- coding: utf-8 -*-
"""اختبارات luna_apostrophe_pair_check — عقد اقتران الفواصل محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_apostrophe_pair_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_apostrophe_pair_check", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_empty_clean(mod):
    assert mod.check_apostrophe_pairs("") == []


def test_even_straight_clean(mod):
    assert mod.check_apostrophe_pairs("قيمة 'عادية' مقفولة") == []


def test_odd_straight_reported(mod):
    issues = mod.check_apostrophe_pairs("فردي ' هنا")
    assert len(issues) == 1
    assert "غير المزدوجة" in issues[0]
    assert "فردي" in issues[0]


def test_contraction_counts_odd(mod):
    issues = mod.check_apostrophe_pairs("don't")
    assert len(issues) == 1


def test_typographic_pair_clean(mod):
    src = "\u2018مقتبس\u2019"
    assert mod.check_apostrophe_pairs(src) == []


def test_two_typographic_pairs_clean(mod):
    src = "\u2018أ\u2019 و\u2018ب\u2019"
    assert mod.check_apostrophe_pairs(src) == []


def test_closer_without_opener(mod):
    src = "\u2019بداية"
    issues = mod.check_apostrophe_pairs(src)
    assert len(issues) == 1
    assert "بلا فاتح" in issues[0]
    assert "الموضع 1" in issues[0]


def test_opener_without_closer(mod):
    src = "\u2018نص"
    issues = mod.check_apostrophe_pairs(src)
    assert len(issues) == 1
    assert "بلا مُغلق" in issues[0]
    assert "الموضع 1" in issues[0]


def test_opener_position_reported(mod):
    src = "اب\u2018تد"
    issues = mod.check_apostrophe_pairs(src)
    assert issues and "الموضع 3" in issues[0]


def test_stats_counts(mod):
    src = "it's \u2018أ\u2018\u2019"
    st = mod.apostrophe_stats(src)
    assert st == {"straight": 1, "left_single": 2, "right_single": 1}


def test_stats_empty(mod):
    assert mod.apostrophe_stats("") == {"straight": 0, "left_single": 0, "right_single": 0}


def test_type_error_arabic(mod):
    with pytest.raises(mod.ApostrophePairError) as ei:
        mod.check_apostrophe_pairs(None)
    assert "نصًا" in str(ei.value)
    with pytest.raises(mod.ApostrophePairError):
        mod.apostrophe_stats(5)
