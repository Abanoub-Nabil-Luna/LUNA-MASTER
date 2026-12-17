"""luna_lru_cache — ذاكرة مؤقتة LRU.

أقل الاستخدامات مؤخرًا بترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class LRUCache:
    "ذاكرة LRU بسعة ثابتة."

    def __init__(self, capacity):
        capacity = int(capacity)
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.capacity = capacity
        self._data = {}
        self._order = []
        self._hits = 0
        self._misses = 0

    def get(self, key, default=None):
        "يقرأ ويحدّث الترتيب."
        if key in self._data:
            self._hits += 1
            self._order.remove(key)
            self._order.append(key)
            return self._data[key]
        self._misses += 1
        return default

    def put(self, key, value):
        "يكتب ويطرد الأقدم عند الحاجة."
        if key in self._data:
            self._order.remove(key)
        elif len(self._data) >= self.capacity:
            oldest = self._order.pop(0)
            del self._data[oldest]
        self._data[key] = value
        self._order.append(key)

    def delete(self, key):
        "يحذف مفتاحًا."
        if key not in self._data:
            raise KeyError(key)
        del self._data[key]
        self._order.remove(key)

    def clear(self):
        "يفرغ الكاش."
        self._data.clear()
        self._order.clear()

    def keys(self):
        "المفاتيح من الأقدم للأحدث."
        return list(self._order)

    def __contains__(self, key):
        return key in self._data

    def __len__(self):
        return len(self._data)

    def stats(self):
        "إحصاءات الاستخدام."
        total = self._hits + self._misses
        ratio = self._hits / total if total else 0.0
        return {"hits": self._hits, "misses": self._misses, "hit_ratio": round(ratio, 4), "size": len(self._data)}


def memoize(func, capacity=128):
    "يغلّف دالة بذاكرة LRU بسيطة."
    cache = LRUCache(capacity)

    def wrapper(*args):
        key = args
        found = cache.get(key, _MISSING)
        if found is not _MISSING:
            return found
        value = func(*args)
        cache.put(key, value)
        return value

    wrapper.cache = cache
    return wrapper


class _Missing:
    "قيمة حارسة."


_MISSING = _Missing()

__all__ = ["LRUCache", "memoize"]
