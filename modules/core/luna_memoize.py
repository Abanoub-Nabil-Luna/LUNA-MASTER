"""luna_memoize — تذكّر نتائج الدوال بحد أقصى واستراتيجيات إخلاء.

تغليف ديكوريتور مع LRU يدوي وإحصاء. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import functools as _functools


def memoize(max_size=None, key_func=None):
    "ديكوريتور تذكّر بحد اختياري."
    def decorator(func):
        cache = {}
        order = []
        stats = {"hits": 0, "misses": 0, "evictions": 0}

        @_functools.wraps(func)
        def wrapper(*args, **kwargs):
            key = key_func(args, kwargs) if key_func else (args, tuple(sorted(kwargs.items())))
            if key in cache:
                stats["hits"] += 1
                if max_size is not None and key in order:
                    order.remove(key)
                    order.append(key)
                return cache[key]
            result = func(*args, **kwargs)
            cache[key] = result
            stats["misses"] += 1
            if max_size is not None:
                order.append(key)
                while len(order) > max_size:
                    oldest = order.pop(0)
                    cache.pop(oldest, None)
                    stats["evictions"] += 1
            return result

        wrapper.cache_clear = cache.clear
        wrapper.cache_stats = stats
        wrapper.cache_contains = lambda key: key in cache
        wrapper.cache_size = lambda: len(cache)
        return wrapper

    return decorator


def lru_cache_simple(max_size=128):
    "LRU مبسط فوق memoize."
    if max_size <= 0:
        raise ValueError("max_size must be positive")
    return memoize(max_size=max_size)


def call_count(func):
    "يعيد (دالة ملفوفة، عدّاد استدعاء)."
    counter = {"calls": 0}

    @_functools.wraps(func)
    def wrapper(*args, **kwargs):
        counter["calls"] += 1
        return func(*args, **kwargs)

    return wrapper, counter


def once(func):
    "ينفذ الدالة مرة واحدة فقط ثم يعيد نفس النتيجة."

    @_functools.wraps(func)
    def wrapper(*args, **kwargs):
        if not wrapper._done:
            wrapper._result = func(*args, **kwargs)
            wrapper._done = True
        return wrapper._result

    wrapper._done = False
    wrapper._result = None
    return wrapper


def cache_key_normalize(args, kwargs):
    "مفتاح موحّد قابل للطباعة."
    parts = [repr(a) for a in args]
    parts += [str(k) + "=" + repr(v) for k, v in sorted(kwargs.items())]
    return "|".join(parts)


def memoize_frozen(func):
    "تذكّر بمفاتيح مُسلسلة (يتقبل أنواع غير قابلة للتجزئة كالقوائم)."
    cache = {}

    @_functools.wraps(func)
    def wrapper(*args, **kwargs):
        key = cache_key_normalize(args, kwargs)
        if key in cache:
            return cache[key]
        result = func(*args, **kwargs)
        cache[key] = result
        return result

    wrapper.cache_clear = cache.clear
    wrapper.cache_size = lambda: len(cache)
    return wrapper


__all__ = [
    "memoize", "lru_cache_simple", "call_count", "once",
    "cache_key_normalize", "memoize_frozen",
]
