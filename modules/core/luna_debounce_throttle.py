"""luna_debounce_throttle — إبطاء وتمرير ندوات عبر الزمن المنطقي.

قرارات قبول/رفض بنافذة زمنية بدون نوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import time as _time


class Debouncer:
    "يقبل أول ندوة ثم يرفض حتى تهدأ النافذة."

    def __init__(self, window=0.5, clock=None):
        if window <= 0:
            raise ValueError("window must be positive")
        self.window = float(window)
        self._clock = clock or _time.time
        self._last_fired = None

    def should_fire(self):
        "قرار القبول."
        now = self._clock()
        if self._last_fired is None or now - self._last_fired >= self.window:
            self._last_fired = now
            return True
        return False

    def time_until_ready(self):
        "الثواني حتى الجاهزية."
        if self._last_fired is None:
            return 0.0
        remaining = self.window - (self._clock() - self._last_fired)
        return max(0.0, remaining)

    def reset(self):
        "إعادة الضبط."
        self._last_fired = None


class Throttle:
    "ممرّر بمعدل أقصى (ندوة كل فاصل)."

    def __init__(self, min_interval=0.1, clock=None):
        if min_interval <= 0:
            raise ValueError("min_interval must be positive")
        self.min_interval = float(min_interval)
        self._clock = clock or _time.time
        self._next_allowed = 0.0
        self._queued = 0
        self._dropped = 0

    def allow(self):
        "قبول أو رفض فوري."
        now = self._clock()
        if now >= self._next_allowed:
            self._next_allowed = now + self.min_interval
            return True
        self._dropped += 1
        return False

    def drop_count(self):
        "عدد المرفوضات."
        return self._dropped


def debounce_predicate(events, window=1.0, clock=None):
    "يرجع قائمة منطقية قبول لسلسلة أزمنة."
    clock = clock or (lambda t: t)
    accepted = []
    last = None
    for index, t in enumerate(events):
        ready = last is None or t - last >= window
        accepted.append(ready)
        if ready:
            last = t
    return accepted


def throttle_schedule(events, min_interval=1.0):
    "يوزع أحداثًا على أقرب مواقع مقبولة."
    out = []
    next_time = None
    for t in events:
        if next_time is None or t >= next_time:
            out.append(t)
            next_time = t + min_interval
        else:
            out.append(next_time)
            next_time = next_time + min_interval
    return out


class RateStat:
    "إحصاء معدل أحداث في نافذة دوّارة."

    def __init__(self, window=1.0, clock=None):
        if window <= 0:
            raise ValueError("window must be positive")
        self.window = float(window)
        self._clock = clock or _time.time
        self._events = []

    def record(self):
        "يسجل حدثًا الآن."
        self._events.append(self._clock())

    def count(self):
        "عدد الأحداث في النافذة."
        now = self._clock()
        self._events = [t for t in self._events if now - t < self.window]
        return len(self._events)

    def rate_per_second(self):
        "المعدل اللحظي."
        return round(self.count() / self.window, 3)


__all__ = [
    "Debouncer", "Throttle", "debounce_predicate",
    "throttle_schedule", "RateStat",
]
