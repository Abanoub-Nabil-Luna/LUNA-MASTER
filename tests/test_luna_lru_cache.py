"""اختبارات luna_lru_cache — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_lru_cache import LRUCache, memoize


def test_put_get():
    cache = LRUCache(2)
    cache.put("a", 1)
    assert cache.get("a") == 1


def test_eviction_order():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.put("c", 3)
    assert "a" not in cache
    assert cache.keys() == ["b", "c"]


def test_get_refreshes_order():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    cache.get("a")
    cache.put("c", 3)
    assert "b" not in cache
    assert cache.get("a") == 1


def test_update_existing():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.put("a", 9)
    assert len(cache) == 1
    assert cache.get("a") == 9


def test_delete_and_clear():
    cache = LRUCache(2)
    cache.put("a", 1)
    cache.delete("a")
    assert len(cache) == 0
    cache.put("b", 2)
    cache.clear()
    assert len(cache) == 0


def test_delete_missing():
    cache = LRUCache(2)
    try:
        cache.delete("zz")
        assert False, "expected KeyError"
    except KeyError:
        pass


def test_capacity_bad():
    try:
        LRUCache(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_stats():
    cache = LRUCache(1)
    cache.put("a", 1)
    cache.get("a")
    cache.get("zz")
    stats = cache.stats()
    assert stats["hits"] == 1 and stats["misses"] == 1


def test_memoize():
    calls = []

    def compute(x):
        calls.append(x)
        return x * 2

    wrapped = memoize(compute, capacity=4)
    assert wrapped(3) == 6
    assert wrapped(3) == 6
    assert calls == [3]
    assert wrapped.cache.stats()["hits"] == 1
