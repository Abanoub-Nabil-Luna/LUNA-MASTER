"""اختبارات ذاكرة LRU: إخلاء، صلاحية، مقاييس صادقة، وعرض حتمي."""

import pytest

from modules.core.luna_lru_cache import (
    LruCache,
    LruCacheError,
    render_stats,
)


# -- الإعداد ------------------------------------------------------------------

def test_capacity_validation():
    with pytest.raises(LruCacheError) as err:
        LruCache(0)
    assert err.value.code == "capacity_invalid"


def test_put_validation_codes():
    cache = LruCache(2)
    with pytest.raises(LruCacheError) as none_value:
        cache.put("k", None, now_ms=0)
    assert none_value.value.code == "value_invalid"
    with pytest.raises(LruCacheError) as bad_ttl:
        cache.put("k", 1, now_ms=0, ttl_ms=0)
    assert bad_ttl.value.code == "ttl_invalid"
    with pytest.raises(LruCacheError) as bad_time:
        cache.put("k", 1, now_ms=-1)
    assert bad_time.value.code == "time_invalid"
    with pytest.raises(LruCacheError) as bad_key:
        cache.get("", now_ms=0)
    assert bad_key.value.code == "key_invalid"


# -- الإخلاء والترتيب ----------------------------------------------------------

def test_eviction_is_exactly_lru():
    cache = LruCache(capacity=2)
    cache.put("a", 1, now_ms=0)
    cache.put("b", 2, now_ms=1)
    cache.get("a", now_ms=2)             # a يصبح الأحدث
    cache.put("c", 3, now_ms=3)          # يُخلّى b
    assert cache.keys_by_recency() == ("a", "c")
    assert cache.get("b", now_ms=4) == (None, False)
    assert cache.get("a", now_ms=4) == (1, True)
    snapshot = cache.metrics_snapshot()
    assert snapshot["evictions"] == 1


def test_update_does_not_evict_and_counts():
    cache = LruCache(capacity=2)
    cache.put("a", 1, now_ms=0)
    cache.put("a", 10, now_ms=1)
    assert len(cache) == 1
    snapshot = cache.metrics_snapshot()
    assert snapshot["updates"] == 1 and snapshot["evictions"] == 0


# -- الصلاحية -----------------------------------------------------------------

def test_ttl_expiry_treated_as_miss_and_removed():
    cache = LruCache(capacity=2)
    cache.put("temp", "قيمة", now_ms=0, ttl_ms=100)
    assert cache.get("temp", now_ms=99) == ("قيمة", True)
    assert cache.get("temp", now_ms=100) == (None, False)   # انتهاء عند الحد
    snapshot = cache.metrics_snapshot()
    assert snapshot["expirations"] == 1
    assert len(cache) == 0


def test_no_ttl_never_expires():
    cache = LruCache(capacity=2)
    cache.put("stable", "قيمة", now_ms=0)
    assert cache.get("stable", now_ms=10**12) == ("قيمة", True)


# -- المقاييس -----------------------------------------------------------------

def test_hit_fraction_and_missing_counts():
    cache = LruCache(capacity=2)
    cache.put("a", 1, now_ms=0)
    cache.get("a", now_ms=1)   # إصابة
    cache.get("ghost", now_ms=1)  # خطأ
    cache.get("ghost", now_ms=1)  # خطأ
    numerator, denominator = cache.metrics.hit_fraction()
    assert (numerator, denominator) == (1, 3)
    with pytest.raises(LruCacheError) as wrong_type:
        cache.get(5, now_ms=0)  # type: ignore[arg-type]
    assert wrong_type.value.code == "key_invalid"


def test_remove_returns_presence():
    cache = LruCache(capacity=2)
    cache.put("a", 1, now_ms=0)
    assert cache.remove("a") is True
    assert cache.remove("a") is False
    assert len(cache) == 0


# -- العرض الحتمي -------------------------------------------------------------

def test_render_stats_deterministic_arabic():
    cache = LruCache(capacity=2)
    cache.put("a", 1, now_ms=0)
    cache.get("a", now_ms=1)
    cache.get("x", now_ms=1)
    once = render_stats(cache)
    assert once == render_stats(cache)
    assert once == (
        "ذاكرة LRU — حجم: 1 | إصابات: 1 | خطأ: 1 | إخلاء: 0 | انتهاء: 0 | نسبة الإصابة: 1/2"
    )
    with pytest.raises(LruCacheError):
        render_stats("nope")  # type: ignore[arg-type]
