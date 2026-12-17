"""اختبارات luna_cache_lfu — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_cache_lfu import LFUCache, frequency_count, lfu_trace


def test_lfu_basic():
    cache = LFUCache(2)
    cache.put("a", 1)
    cache.put("b", 2)
    assert cache.get("a") == 1
    cache.put("c", 3)
    assert len(cache) == 2
    assert cache.get("b") is None
    assert cache.get("a") == 1
    assert cache.get("c") == 3


def test_lfu_eviction_order():
    cache = LFUCache(2)
    cache.put("x", 1)
    cache.put("y", 2)
    cache.put("x", 10)
    cache.put("z", 3)
    assert cache.get("y") is None
    assert cache.get("x") == 10


def test_lfu_update_resets():
    cache = LFUCache(1)
    cache.put("only", 1)
    cache.put("only", 2)
    assert cache.get("only") == 2
    assert len(cache) == 1


def test_bad_capacity():
    try:
        LFUCache(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_trace():
    outputs = lfu_trace(2, ["put:a:1", "put:b:2", "get:a", "put:c:3", "get:b", "get:c"])
    assert outputs == [1, None, 3]


def test_trace_bad():
    try:
        lfu_trace(1, ["bogus"])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_frequency():
    counts = frequency_count(["a", "b", "a"])
    assert counts["a"] == 2 and counts["b"] == 1
    assert list(counts)[0] == "a"
    assert frequency_count([]) == {}
