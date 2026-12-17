# -*- coding: utf-8 -*-
"""لفّ مقاييس الخادم المحلي: دقيقة → ساعة → يوم.

أحداث بعدّادات لكل دقيقة، تجميعها لساعات وأيام محصورة،
وقمم (أقصى دقيقة) لكل ساعة. أرقام مُمررة فقط — بلا ساعة حائط.
"""

from __future__ import annotations

from dataclasses import dataclass, field

_MAX_MINUTES = 1440  # يوم كامل من الدقائق
_MAX_HOURS = 48


@dataclass
class MinuteBucket:
    """دلو دقيقة: عدّادات أحداث."""

    minute: int  # دقائق منذ بداية الأسبوع أو أي مرجع تزايدي
    counts: dict[str, int] = field(default_factory=dict)

    def add(self, kind: str, n: int = 1) -> None:
        if n < 0:
            raise ValueError("عدد سالب")
        self.counts[kind] = self.counts.get(kind, 0) + n

    @property
    def total(self) -> int:
        return sum(self.counts.values())


class MetricsRollup:
    """مجمع مقاييس: دقائق حديثة، ساعات مجمعة، قمم."""

    def __init__(self) -> None:
        self._minutes: list[MinuteBucket] = []
        self._hourly: dict[int, dict[str, int]] = {}
        self._peaks: dict[int, int] = {}  # hour -> أعلى دقيقة total

    def record(self, minute: int, kind: str, n: int = 1) -> None:
        if minute < 0:
            raise ValueError("دقيقة سالبة")
        if not kind:
            raise ValueError("نوع فارغ")
        # دقائق مرتبة تصاعديًا؛ القديم يُقص
        if self._minutes and minute < self._minutes[-1].minute:
            raise ValueError("دقيقة رجعية")
        bucket = self._minutes[-1] if self._minutes and self._minutes[-1].minute == minute else None
        if bucket is None:
            bucket = MinuteBucket(minute)
            self._minutes.append(bucket)
            while len(self._minutes) > _MAX_MINUTES:
                self._minutes.pop(0)
        bucket.add(kind, n)

        hour = minute // 60
        h = self._hourly.setdefault(hour, {})
        h[kind] = h.get(kind, 0) + n
        self._peaks[hour] = max(self._peaks.get(hour, 0), bucket.total)
        # سقف ساعات
        if len(self._hourly) > _MAX_HOURS:
            oldest = min(self._hourly)
            del self._hourly[oldest]
            del self._peaks[oldest]

    def hourly(self, hour: int) -> dict[str, int]:
        return dict(self._hourly.get(hour, {}))

    def peak_of(self, hour: int) -> int:
        return self._peaks.get(hour, 0)

    def known_hours(self) -> list[int]:
        return sorted(self._hourly)

    def last_minutes(self, n: int) -> list[MinuteBucket]:
        if n <= 0:
            return []
        return self._minutes[-n:]

    def grand_total(self) -> int:
        return sum(b.total for b in self._minutes)

    def reset(self) -> None:
        self._minutes.clear()
        self._hourly.clear()
        self._peaks.clear()
