"""luna_ttl_cache — ذاكرة مؤقتة بعمر زمني لكل عنصر.

انتهاء تلقائي، تنظيف كسول، وإحصاءات إصابة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import time as _time


class TTLCache:
    "قاموس بانتهاء زمني موحد أو لكل عنصر."

    def __init__(self, ttl=60.0, max_size=None, clock=None):
        if ttl <= 0:
            raise ValueError("ttl must be positive")
        self.ttl = float(ttl)
        self.max_size = max_size
        self._clock = clock or _time.time
        self._store = {}
        self._hits = 0
        self._misses = 0

    def set(self, key, value, ttl=None):
        "يضبط قيمة بعمر اختياري خاص."
        expires = self._clock() + (float(ttl) if ttl is not None else self.ttl)
        self._store[key] = (value, expires)
        if self.max_size is not None and len(self._store) > self.max_size:
            self._evict_oldest()

    def get(self, key, default=None):
        "يقرأ قيمة حية أو الافتراضي."
        entry = self._store.get(key)
        if entry is None:
            self._misses += 1
            return default
        value, expires = entry
        if self._clock() >= expires:
            del self._store[key]
            self._misses += 1
            return default
        self._hits += 1
        return value

    def delete(self, key):
        "يحذف مفتاحًا؛ True لو وُجد."
        return self._store.pop(key, None) is not None

    def has(self, key):
        "هل المفتاح حي؟"
        return key in self._store and self._clock() < self._store[key][1]

    def _evict_oldest(self):
        if not self._store:
            return
        oldest = min(self._store, key=lambda k: self._store[k][1])
        del self._store[oldest]

    def purge_expired(self):
        "ينظف المنتهي؛ يرجع عدد المحذوف."
        now = self._clock()
        expired = [k for k, (_v, exp) in self._store.items() if now >= exp]
        for k in expired:
            del self._store[k]
        return len(expired)

    def keys(self):
        "المفاتيح الحية فقط."
        now = self._clock()
        return [k for k, (_v, exp) in self._store.items() if now < exp]

    def items(self):
        "الأزواج الحية."
        now = self._clock()
        return [(k, v) for k, (v, exp) in self._store.items() if now < exp]

    def __len__(self):
        return len(self.keys())

    def clear(self):
        "يفضي الكاش."
        self._store.clear()

    def stats(self):
        "إحصاءات إصابة."
        total = self._hits + self._misses
        rate = round(self._hits / total, 3) if total else 0.0
        return {"hits": self._hits, "misses": self._misses, "hit_rate": rate}

    def ttl_of(self, key):
        "الثواني المتبقية لمفتاح أو None."
        entry = self._store.get(key)
        if entry is None:
            return None
        remaining = entry[1] - self._clock()
        return max(0.0, remaining) if remaining > 0 else None


__all__ = [
    "TTLCache",
]
