# -*- coding: utf-8 -*-
"""اختبارات سجل البحث — pytest محلي خالص."""

import pytest

from modules.core.loky_link_search_history import SearchHistory, SearchHistoryError


def test_record_and_count():
    h = SearchHistory()
    assert h.record("فاتورة", 100) is True
    assert h.record("فاتورة", 200) is True
    assert h.record("  فاتورة  ", 300) is True  # تطبيع مسافات
    assert h.count("فاتورة") == 3
    assert h.count("غير موجود") == 0
    assert h.record("", 1) is False
    assert h.record(None, 1) is False
    assert h.record("ط" * 101, 1) is False


def test_popular_and_recent():
    h = SearchHistory()
    h.record("أ", 100); h.record("أ", 110); h.record("أ", 120)
    h.record("ب", 200)
    h.record("ج", 300)
    assert h.popular(2) == ["أ", "ب"]
    assert h.recent(2) == ["ج", "ب"]
    assert h.popular(0) == []
    assert h.recent(0) == []


def test_capacity_eviction():
    h = SearchHistory(capacity=10)
    for i in range(10):
        h.record("q" + str(i), i)
    h.record("مكرر", 100); h.record("مكرر", 101)
    h.record("جديد", 200)  # يطرد الأقل شيوعًا الأقدم
    assert h.size() == 10
    assert h.count("q0") == 0  # الأقدم أُسقط
    assert h.count("مكرر") == 2


def test_forget_clear_validation():
    h = SearchHistory()
    h.record("س1", 1)
    assert h.forget("س1") is True
    assert h.forget("س1") is False
    h.record("س2", 2)
    h.clear()
    assert h.size() == 0
    with pytest.raises(SearchHistoryError):
        SearchHistory(capacity=5)
    with pytest.raises(SearchHistoryError):
        SearchHistory(capacity=2000)
