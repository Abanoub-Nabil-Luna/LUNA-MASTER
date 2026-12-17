"""luna_rate_limiter — حادّ معدل نوافذ ثابتة.

سماحيات حسب المفتاح داخل نافذة زمنية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class FixedWindowLimiter:
    "حد ثابت لكل نافذة زمنية لكل مفتاح."

    def __init__(self, max_events, window_seconds, now=0.0):
        max_events = int(max_events)
        window_seconds = float(window_seconds)
        if max_events < 1:
            raise ValueError("max_events must be >= 1")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be > 0")
        self.max_events = max_events
        self.window_seconds = window_seconds
        self._hits = {}
        self._now = float(now)

    def _advance(self, now):
        "يحدّث الزمن الحالي."
        now = float(now)
        if now < self._now:
            raise ValueError("time moved backwards")
        self._now = now

    def allow(self, key, now=None):
        "هل يُسمح بحدث الآن؟"
        if now is not None:
            self._advance(now)
        current = self._now
        start, count = self._hits.get(key, (current, 0))
        if current - start >= self.window_seconds:
            start, count = current, 0
        if count >= self.max_events:
            self._hits[key] = (start, count)
            return False
        self._hits[key] = (start, count + 1)
        return True

    def remaining(self, key):
        "المتبقي في النافذة."
        start, count = self._hits.get(key, (self._now, 0))
        if self._now - start >= self.window_seconds:
            return self.max_events
        return max(0, self.max_events - count)

    def reset_key(self, key):
        "يصفّر مفتاحًا."
        self._hits.pop(key, None)

    def reset_all(self):
        "يصفّر الكل."
        self._hits.clear()

    def usage(self, key):
        "الاستخدام الحالي."
        start, count = self._hits.get(key, (self._now, 0))
        if self._now - start >= self.window_seconds:
            return 0
        return count


class TokenBucket:
        "دلو رموز: معدل مع سعة انفجار."

    def __init__(self, capacity, refill_per_second, now=0.0):
        capacity = float(capacity)
        refill = float(refill_per_second)
        if capacity <= 0 or refill <= 0:
            raise ValueError("capacity and refill must be positive")
        self.capacity = capacity
        self.refill_per_second = refill
        self._tokens = capacity
        self._now = float(now)

    def _refill(self, now):
        now = float(now)
        if now < self._now:
            raise ValueError("time moved backwards")
        self._tokens = min(self.capacity,
                           self._tokens + (now - self._now) * self.refill_per_second)
        self._now = now

    def try_consume(self, amount=1.0, now=None):
        "يستهلك رموزًا إن توفرت."
        amount = float(amount)
        if amount <= 0:
            raise ValueError("amount must be positive")
        if now is not None:
            self._refill(now)
        if self._tokens >= amount:
            self._tokens -= amount
            return True
        return False

    def available(self):
        "الرموز المتاحة."
        return round(self._tokens, 4)

    def time_to_fill(self):
        "ثوانٍ حتى الامتلاء الكامل."
        return round((self.capacity - self._tokens) / self.refill_per_second, 4)


__all__ = ["FixedWindowLimiter", "TokenBucket"]
