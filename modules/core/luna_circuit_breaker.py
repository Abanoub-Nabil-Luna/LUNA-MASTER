"""luna_circuit_breaker — قاطع دائرة لحماية الندوات الفاشلة.

حالات مغلقة/مفتوحة/نصف مفتوحة بعتبات وأزمنة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import time as _time

CLOSED = "closed"
OPEN = "open"
HALF_OPEN = "half_open"


class CircuitBreaker:
    "قاطع دائرة بعتبة فشل ونافذة استرداد."

    def __init__(self, failure_threshold=5, recovery_seconds=30.0, clock=None):
        if failure_threshold < 1:
            raise ValueError("failure_threshold must be >= 1")
        if recovery_seconds <= 0:
            raise ValueError("recovery_seconds must be positive")
        self.failure_threshold = int(failure_threshold)
        self.recovery_seconds = float(recovery_seconds)
        self._clock = clock or _time.time
        self.state = CLOSED
        self._failures = 0
        self._successes_in_half_open = 0
        self._opened_at = 0.0
        self._total_calls = 0
        self._total_rejects = 0

    def allow(self):
        "هل تُسمح المحاولة الآن؟"
        if self.state == CLOSED:
            return True
        if self.state == OPEN:
            if self._clock() - self._opened_at >= self.recovery_seconds:
                self.state = HALF_OPEN
                self._successes_in_half_open = 0
                return True
            self._total_rejects += 1
            return False
        return True

    def record_success(self):
        "يسجل نجاح محاولة."
        self._total_calls += 1
        if self.state == HALF_OPEN:
            self._successes_in_half_open += 1
            if self._successes_in_half_open >= 2:
                self._to_closed()
        elif self.state == OPEN:
            self._failures = max(0, self._failures - 1)

    def record_failure(self):
        "يسجل فشل محاولة."
        self._total_calls += 1
        self._failures += 1
        if self.state == HALF_OPEN:
            self._to_open()
        elif self._failures >= self.failure_threshold:
            self._to_open()

    def _to_open(self):
        self.state = OPEN
        self._opened_at = self._clock()

    def _to_closed(self):
        self.state = CLOSED
        self._failures = 0

    def call(self, func, *args, **kwargs):
        "ينفذ دالة عبر القاطع."
        if not self.allow():
            raise RuntimeError("circuit open; call rejected")
        try:
            result = func(*args, **kwargs)
        except Exception:
            self.record_failure()
            raise
        self.record_success()
        return result

    def stats(self):
        "إحصاءات القاطع."
        return {
            "state": self.state,
            "failures": self._failures,
            "calls": self._total_calls,
            "rejects": self._total_rejects,
        }

    def reset(self):
        "يعيد للوضع المغلق."
        self._to_closed()
        self._total_rejects = 0
        self._total_calls = 0
        self._successes_in_half_open = 0


class RetryPolicy:
    "سياسة إعادة محاولة بحد أقصى وتأخير ثابت."

    def __init__(self, max_attempts=3, delay=0.1, retry_on=Exception):
        if max_attempts < 1:
            raise ValueError("max_attempts must be >= 1")
        if delay < 0:
            raise ValueError("delay must be >= 0")
        self.max_attempts = int(max_attempts)
        self.delay = float(delay)
        self.retry_on = retry_on

    def run(self, func, *args, **kwargs):
        "ينفذ مع إعادة المحاولة."
        last_error = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return func(*args, **kwargs), attempt
            except self.retry_on as exc:
                last_error = exc
                if attempt < self.max_attempts:
                    _time.sleep(self.delay)
        raise RuntimeError("all attempts failed") from last_error


__all__ = [
    "CLOSED", "OPEN", "HALF_OPEN", "CircuitBreaker", "RetryPolicy",
]
