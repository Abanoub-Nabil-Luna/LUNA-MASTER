# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لدفتر ذاكرة الوسائط."""
import pytest

from modules.core.loky_link_media_cache import MediaCacheLedger


def test_put_tracks_usage():
    l = MediaCacheLedger(budget_bytes=1000)
    l.put("a", 300)
    l.put("b", 200)
    s = l.stats()
    assert s["entries"] == 2
    assert s["used_bytes"] == 500
    assert s["free_bytes"] == 500


def test_eviction_lru_order():
    l = MediaCacheLedger(budget_bytes=1000)
    l.put("a", 400)
    l.put("b", 400)
    l.touch("a")                 # a يصبح الأحدث
    evicted = l.put("c", 400)    # يجب إخلاء b أولًا ثم ربما لا شيء آخر
    assert evicted == ["b"]
    assert l.used_bytes() == 800


def test_multi_eviction_until_fit():
    l = MediaCacheLedger(budget_bytes=1000)
    l.put("a", 300)
    l.put("b", 300)
    l.put("c", 300)
    evicted = l.put("d", 500)    # تحتاج إخلاء 400: a ثم b
    assert evicted == ["a", "b"]
    assert set(l._entries.keys()) == {"c", "d"}


def test_update_same_id_replaces():
    l = MediaCacheLedger(budget_bytes=1000)
    l.put("a", 300)
    l.put("b", 300)
    evicted = l.put("a", 500)    # تحديث a: الأحدث، يُخلّى b
    assert evicted == ["b"]
    assert l.used_bytes() == 500


def test_oversized_entry_rejected():
    l = MediaCacheLedger(budget_bytes=1000)
    with pytest.raises(ValueError):
        l.put("huge", 2000)
    with pytest.raises(ValueError):
        l.put("zero", 0)


def test_remove_and_touch():
    l = MediaCacheLedger(budget_bytes=1000)
    l.put("a", 100)
    assert l.touch("a") is True
    assert l.touch("x") is False
    assert l.remove("a") == 100
    assert l.remove("a") == 0


def test_evict_older_than():
    l = MediaCacheLedger(budget_bytes=1000)
    l.put("old", 100)
    l.put("new", 100)
    assert l.evict_older_than(2) == ["old"]
    assert set(l._entries.keys()) == {"new"}


def test_validation():
    with pytest.raises(ValueError):
        MediaCacheLedger(budget_bytes=0)
    with pytest.raises(ValueError):
        MediaCacheLedger().put("  ", 10)
