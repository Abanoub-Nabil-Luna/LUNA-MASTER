"""Bounded LRU cache with TTL and honest hit/miss metrics (pure, injectable clock).

A memory-bounded cache for LUNA internals: least-recently-used eviction at an
exact capacity, optional per-entry time-to-live evaluated against a caller
supplied now_ms (لا ساعة خفية)، وعدادات صادقة للإصابات والخطأ والإخلاء
وانتهاء الصلاحية — لا قيم منتهية تُعاد كأنها حية.

Design:
- entries حية فقط: المنتهي يُعامل كغياب (miss + expiry counter) ويُزال؛
- get يحدث ترتيب الاستخدام؛ put يدرج/يحدث ويُخلّي الأقدم عند الامتلاء؛
- القيم None ممنوعة (تمييز الغياب)، والمفاتيح نصوص غير فارغة ضمن سقف؛
- metrics(): عدادات دقيقة + نسبة إصابة كسر مختزل؛
- render_stats: ملخص عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

# حدود صارمة.
_MAX_CAPACITY = 10_000
_MAX_KEY = 200


class LruCacheError(ValueError):
    """خطأ استخدام الذاكرة: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _reduce(numerator: int, denominator: int) -> tuple[int, int]:
    import math
    if denominator == 0:
        return (0, 1)
    common = math.gcd(numerator, denominator)
    return (numerator // common, denominator // common)


@dataclass
class _Entry:
    """إدخال داخلي: قيمة ومللي إدخال وانتهاء اختياري."""

    value: Any
    stored_ms: int
    expires_ms: int | None = None


@dataclass
class CacheMetrics:
    """عدادات صادقة: إصابات، خطأ، إخلاء سعة، انتهاء صلاحية، تحديثات."""

    hits: int = 0
    misses: int = 0
    evictions: int = 0
    expirations: int = 0
    updates: int = 0

    @property
    def lookups(self) -> int:
        return self.hits + self.misses

    def hit_fraction(self) -> tuple[int, int]:
        return _reduce(self.hits, self.lookups)


class LruCache:
    """ذاكرة LRU محدودة بصلاحية ومقاييس صادقة."""

    def __init__(self, capacity: int) -> None:
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1 or capacity > _MAX_CAPACITY:
            raise LruCacheError("capacity_invalid", "السعة عدد صحيح بين 1 و " + str(_MAX_CAPACITY))
        self._capacity = capacity
        self._entries: dict[str, _Entry] = {}
        self._order: list[str] = []          # الأحدث استخدامًا في النهاية
        self.metrics = CacheMetrics()

    # -- داخلية ------------------------------------------------------------------

    def _touch(self, key: str) -> None:
        if key in self._order:
            self._order.remove(key)
        self._order.append(key)

    def _is_expired(self, entry: _Entry, now_ms: int) -> bool:
        return entry.expires_ms is not None and now_ms >= entry.expires_ms

    def _drop(self, key: str, counter: str) -> None:
        del self._entries[key]
        self._order.remove(key)
        setattr(self.metrics, counter, getattr(self.metrics, counter) + 1)

    # -- القراءة ------------------------------------------------------------------

    def get(self, key: str, now_ms: int) -> Any:
        """يجلب قيمة حية أو يرفع KeyError الرمزي عبر إعادة None؟ لا —
        يعيد (قيمة, وجدت) لتمييز القيم الفارغة عن الغياب بلا استثناءات."""
        if not isinstance(key, str) or not key or len(key) > _MAX_KEY:
            raise LruCacheError("key_invalid", "المفتاح نص غير فارغ ضمن السقف")
        if not isinstance(now_ms, int) or isinstance(now_ms, bool) or now_ms < 0:
            raise LruCacheError("time_invalid", "الزمن عدد مللي غير سالب")
        entry = self._entries.get(key)
        if entry is None:
            self.metrics.misses += 1
            return (None, False)
        if self._is_expired(entry, now_ms):
            self._drop(key, "expirations")
            self.metrics.misses += 1
            return (None, False)
        self._touch(key)
        self.metrics.hits += 1
        return (entry.value, True)

    # -- الكتابة ------------------------------------------------------------------

    def put(self, key: str, value: Any, now_ms: int, ttl_ms: int | None = None) -> None:
        """يدرج أو يحدّث؛ None ممنوعة، وTTL عدد مللي موجب أو None."""
        if not isinstance(key, str) or not key or len(key) > _MAX_KEY:
            raise LruCacheError("key_invalid", "المفتاح نص غير فارغ ضمن السقف")
        if value is None:
            raise LruCacheError("value_invalid", "القيم None ممنوعة لتمييز الغياب")
        if not isinstance(now_ms, int) or isinstance(now_ms, bool) or now_ms < 0:
            raise LruCacheError("time_invalid", "الزمن عدد مللي غير سالب")
        if ttl_ms is not None and (not isinstance(ttl_ms, int) or isinstance(ttl_ms, bool) or ttl_ms < 1):
            raise LruCacheError("ttl_invalid", "TTL عدد مللي موجب أو None")
        expires = (now_ms + ttl_ms) if ttl_ms is not None else None
        if key in self._entries:
            self._entries[key] = _Entry(value=value, stored_ms=now_ms, expires_ms=expires)
            self._touch(key)
            self.metrics.updates += 1
            return
        if len(self._entries) >= self._capacity:
            victim = self._order[0]
            self._drop(victim, "evictions")
        self._entries[key] = _Entry(value=value, stored_ms=now_ms, expires_ms=expires)
        self._order.append(key)

    def remove(self, key: str) -> bool:
        """يزيل مفتاحًا حيًا؛ يعيد هل وُجد (بلا عدّ خطأ)."""
        if key not in self._entries:
            return False
        del self._entries[key]
        self._order.remove(key)
        return True

    # -- الحالة ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._entries)

    def keys_by_recency(self) -> tuple[str, ...]:
        """المفاتيح من الأقدم استخدامًا إلى الأحدث."""
        return tuple(self._order)

    def metrics_snapshot(self) -> dict[str, int]:
        """لقطة عدادات حتمية."""
        return {
            "hits": self.metrics.hits,
            "misses": self.metrics.misses,
            "evictions": self.metrics.evictions,
            "expirations": self.metrics.expirations,
            "updates": self.metrics.updates,
        }


def render_stats(cache: LruCache) -> str:
    """يرندر إحصاءات الذاكرة عربيًا بشكل حتمي."""
    if not isinstance(cache, LruCache):
        raise LruCacheError("cache_invalid", "المُرندَر يتطلب LruCache")
    snapshot = cache.metrics_snapshot()
    numerator, denominator = cache.metrics.hit_fraction()
    return (
        "ذاكرة LRU — حجم: " + str(len(cache))
        + " | إصابات: " + str(snapshot["hits"])
        + " | خطأ: " + str(snapshot["misses"])
        + " | إخلاء: " + str(snapshot["evictions"])
        + " | انتهاء: " + str(snapshot["expirations"])
        + " | نسبة الإصابة: " + str(numerator) + "/" + str(denominator)
    )


__all__ = [
    "LruCacheError",
    "CacheMetrics",
    "LruCache",
    "render_stats",
]
