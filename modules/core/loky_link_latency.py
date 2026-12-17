# -*- coding: utf-8 -*-
"""قياس زمن استجابة الخادم المحلي (عينات محلية صرف).

عينات زمن بالميلي ثانية من الرفيق، ملخص (متوسط/أعلى/أدنى)
ونسبة بطء عن عتبة. لا شبكة هنا — أرقام مُمررة فقط.
"""

from __future__ import annotations

from dataclasses import dataclass

_SLOW_MS = 500
_MAX_SAMPLES = 100


@dataclass
class LatencySummary:
    """ملخص عينات: عدد، متوسط، أدنى، أعلى، نسبة البطيء."""

    count: int
    avg_ms: int
    min_ms: int
    max_ms: int
    slow_percent: int


class LatencyMeter:
    """مقايض زمن استجابة بعينات محصورة."""

    def __init__(self, slow_ms: int = _SLOW_MS, max_samples: int = _MAX_SAMPLES) -> None:
        if slow_ms <= 0 or max_samples <= 0:
            raise ValueError("عتبات غير صالحة")
        self._slow = slow_ms
        self._max = max_samples
        self._samples: list[int] = []

    def record(self, ms: int) -> bool:
        """تسجيل عينة موجبة؛ يُسقط الأقدم عند امتلاء العينات."""
        if ms < 0:
            return False
        self._samples.append(ms)
        while len(self._samples) > self._max:
            self._samples.pop(0)
        return True

    def summary(self) -> LatencySummary:
        """ملخص العينات الحالية (صفرية عند الفراغ)."""
        if not self._samples:
            return LatencySummary(0, 0, 0, 0, 0)
        n = len(self._samples)
        avg = sum(self._samples) // n
        slow = sum(1 for x in self._samples if x >= self._slow)
        return LatencySummary(n, avg, min(self._samples), max(self._samples), (slow * 100) // n)

    def is_degraded(self) -> bool:
        """متدهور: متوسط فوق العتبة أو بطيء ≥ 20%."""
        s = self.summary()
        if s.count == 0:
            return False
        return s.avg_ms >= self._slow or s.slow_percent >= 20

    def clear(self) -> None:
        self._samples.clear()

    def size(self) -> int:
        return len(self._samples)
