# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لاقتراحات البحث (شبكة معطلة دائمًا)."""
import pytest
from datetime import datetime, timedelta, timezone

from modules.core.loky_link_search_suggest import SearchSuggester

NOW = datetime(2025, 1, 15, 12, 0, 0, tzinfo=timezone.utc)


def test_requires_min_prefix():
    s = SearchSuggester(min_prefix=3)
    s.record_query("بحث", NOW)
    assert s.suggest("ب", NOW) == []
    assert s.suggest("", NOW) == []


def test_history_completion_ranks_first():
    s = SearchSuggester()
    s.record_query("حساب البنك", NOW)
    out = s.suggest("حساب", NOW)
    assert out and out[0][0] == "حساب البنك" and out[0][1] == "سجل"


def test_exact_query_not_suggested_again():
    s = SearchSuggester()
    s.record_query("موعد", NOW)
    assert s.suggest("موعد", NOW) == []


def test_vocab_fallback_and_cap():
    s = SearchSuggester(max_suggestions=3)
    s.learn_terms("سفر جدة سفر إجازة سفر مطار جدة")
    out = s.suggest("س", NOW)
    assert len(out) <= 3
    assert out[0][0] == "سفر" and out[0][1] == "مفردات"


def test_ttl_drops_stale_queries():
    s = SearchSuggester(history_ttl_days=30)
    s.record_query("قديم", NOW - timedelta(days=60))
    s.record_query("جديد", NOW)
    assert s.drop_older_than(NOW) == 1
    assert s.history_size() == 1
    assert s.suggest("قديم", NOW) == []


def test_validation_errors():
    with pytest.raises(ValueError):
        SearchSuggester(max_suggestions=0)
    with pytest.raises(ValueError):
        SearchSuggester(min_prefix=0)
    with pytest.raises(ValueError):
        SearchSuggester(history_ttl_days=0)


def test_naive_datetime_accepted():
    s = SearchSuggester()
    s.record_query("فاتورة", NOW)
    out = s.suggest("فات", NOW.replace(tzinfo=None))
    assert out and out[0][0] == "فاتورة"
