"""اختبارات luna_memoize — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_memoize import (
    call_count,
    cache_key_normalize,
    lru_cache_simple,
    memoize,
    memoize_frozen,
    once,
)


def test_memoize_hits():
    calls = []

    @memoize()
    def square(x):
        calls.append(x)
        return x * x

    assert square(4) == 16
    assert square(4) == 16
    assert calls == [4]
    assert square.cache_stats()["hits"] == 1


def test_memoize_distinct_args():
    @memoize()
    def add(a, b):
        return a + b

    assert add(1, 2) == 3
    assert add(2, 1) == 3
    assert add.cache_size() == 2


def test_memoize_max_size_eviction():
    @memoize(max_size=2)
    def ident(x):
        return x

    ident(1)
    ident(2)
    ident(3)
    assert ident.cache_size() == 2
    assert ident.cache_stats()["evictions"] == 1


def test_memoize_kwargs():
    @memoize()
    def pow_(base, exp=2):
        return base ** exp

    assert pow_(3, exp=2) == 9
    assert pow_(3) == 9
    assert pow_(3, exp=3) == 27


def test_cache_clear():
    @memoize()
    def f(x):
        return x + 1

    f(1)
    f.cache_clear()
    assert f.cache_size() == 0


def test_lru_simple_rejects_bad_size():
    try:
        lru_cache_simple(0)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_call_count():
    def double(x):
        return x * 2

    wrapped, counter = call_count(double)
    wrapped(1)
    wrapped(2)
    assert counter["calls"] == 2


def test_once():
    @once
    def config():
        return {"mode": "prod"}

    a = config()
    b = config()
    assert a is b


def test_cache_key_normalize():
    key = cache_key_normalize((1, "a"), {"b": 2})
    assert key == "1|'a'|b=2"


def test_memoize_frozen_unhashable_args():
    @memoize_frozen
    def total(items):
        return sum(items)

    assert total([1, 2, 3]) == 6
    assert total([1, 2, 3]) == 6
    assert total.cache_size() == 1


def test_memoize_preserves_name():
    @memoize()
    def documented(x):
        "وثيقة."
        return x

    assert documented.__name__ == "documented"
    assert documented.__doc__ == "وثيقة."
