"""luna_token_bucket — تحديد المعدل بدلو الرموز والنافذة الثابتة.

معدلات موحدة وقابلة للتخصيص مع نوم محسوب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import time as _time


class TokenBucket:
    "دلو رموز بسعة ومعدل تجديد."

    def __init__(self, rate, capacity, clock=None):
        if rate <= 0:
            raise ValueError("rate must be positive")
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self.rate = float(rate)
        self.capacity = float(capacity)
        self._clock = clock or _time.time
        self._tokens = float(capacity)
        self._last = self._clock()

    def _refill(self):
        now = self._clock()
        elapsed = max(0.0, now - self._last)
        self._tokens = min(self.capacity, self._tokens + elapsed * self.rate)
        self._last = now

    def try_acquire(self, tokens=1.0):
        "يحاول أخذ رموز؛ True لو نجح دون انتظار."
        tokens = float(tokens)
        if tokens > self.capacity:
            raise ValueError("request exceeds capacity")
        self._refill()
        if self._tokens >= tokens:
            self._tokens -= tokens
            return True
        return False

    def acquire(self, tokens=1.0):
        "ينتظر حتى تتاح الرموز (نوم فعلي)."
        tokens = float(tokens)
        if tokens > self.capacity:
            raise ValueError("request exceeds capacity")
        while True:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return 0.0
            deficit = tokens - self._tokens
            wait = deficit / self.rate
            _time.sleep(min(wait, 0.05))

    def available(self):
        "الرموز المتاحة حاليًا."
        self._refill()
        return round(self._tokens, 3)

    def wait_time(self, tokens=1.0):
        "الزمن المتوقع حتى يتاح الطلب."
        tokens = float(tokens)
        self._refill()
        if self._tokens >= tokens:
            return 0.0
        return round((tokens - self._tokens) / self.rate, 4)

    def reset(self):
        "يعيد الدلو ممتلئًا."
        self._tokens = self.capacity
        self._last = self._clock()


class FixedWindowLimiter:
    "محدد نافذة ثابتة بعدد أقصى لكل نافذة."

    def __init__(self, limit, window_seconds=1.0, clock=None):
        if limit <= 0:
            raise ValueError("limit must be positive")
        if window_seconds <= 0:
            raise ValueError("window_seconds must be positive")
        self.limit = int(limit)
        self.window = float(window_seconds)
        self._clock = clock or _time.time
        self._window_start = self._clock()
        self._used = 0

    def try_acquire(self):
        "محاولة استهلاك حصة النافذة الحالية."
        now = self._clock()
        if now - self._window_start >= self.window:
            self._window_start = now
            self._used = 0
        if self._used < self.limit:
            self._used += 1
            return True
        return False

    def remaining(self):
        "المتبقي في النافذة الحالية."
        now = self._clock()
        if now - self._window_start >= self.window:
            return self.limit
        return self.limit - self._used

    def window_index(self):
        "رقم النافذة الحالية."
        return int((self._clock() - self._window_start) // self.window) + 1


def rate_per_second(bucket, tokens=1.0):
    "أقصى معدل فعلي بالطلبات/ثانية."
    if not isinstance(bucket, TokenBucket):
        raise ValueError("bucket must be a TokenBucket")
    return round(min(bucket.rate, bucket.capacity / max(tokens, 1e-9)), 3)


__all__ = [
    "TokenBucket", "FixedWindowLimiter", "rate_per_second",
]
