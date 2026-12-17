# -*- coding: utf-8 -*-
"""مقياس عمق الطابور (S-ADJ) — عتبتان مع هيستيري حتمي.

إنذار العمق المتذبذب يفقد ثقته؛ هذا المقياس يطبق هيستيري:
إنذار فوق الحد العالي حصرًا، وهدوء تحت الحد المنخفض حصرًا،
وبينهما تبقى الحالة السابقة — بلا ساعة ولا I/O.

العقد:
- العتبات: 0 ≤ low ≤ high؛ high ≥1.
- القراءة: عدد غير سالب — غير ذلك ⇒ خطأ صريح.
- عداد الدخول في الإنذار يحصى عند الانتقال فقط.
"""
from __future__ import annotations

__all__ = ["QueueDepthGauge", "GaugeError"]


class GaugeError(ValueError):
    """قراءة مقياس تالفة — رسائل عربية."""


class QueueDepthGauge:
    """مقياس عمق بهيستيري — حتمي."""

    def __init__(self, low_threshold: object, high_threshold: object) -> None:
        if not isinstance(low_threshold, int) or isinstance(low_threshold, bool) or low_threshold < 0:
            raise GaugeError(f"العتبة المنخفضة عدد غير سالب: {low_threshold!r}")
        if not isinstance(high_threshold, int) or isinstance(high_threshold, bool) or high_threshold < 1:
            raise GaugeError(f"العتبة العالية ≥1: {high_threshold!r}")
        if low_threshold > high_threshold:
            raise GaugeError("المنخفضة ≤ العالية")
        self._low = low_threshold
        self._high = high_threshold
        self._alerting = False
        self._alert_entries = 0
        self._readings = 0

    @property
    def state(self) -> str:
        return "alert" if self._alerting else "normal"

    def observe(self, depth: object) -> "dict":
        """يلاحظ قراءة عمق — يحدد الحالة بقواعد الهيستيري."""
        if not isinstance(depth, int) or isinstance(depth, bool) or depth < 0:
            raise GaugeError(f"العمق عدد غير سالب: {depth!r}")
        self._readings += 1
        previous = self._alerting
        if not self._alerting and depth > self._high:
            self._alerting = True
        elif self._alerting and depth < self._low:
            self._alerting = False
        if self._alerting and not previous:
            self._alert_entries += 1
        message = ("العمق تجاوز الحد العالي"
                   if self._alerting and not previous
                   else "عاد العمق تحت المنخفض"
                   if previous and not self._alerting
                   else "الوضع مستقر")
        return {"state": self.state, "depth": depth, "message": message,
                "entered_alert": self._alerting and not previous}

    def stats(self) -> "dict":
        return {"low": self._low, "high": self._high,
                "alert_entries": self._alert_entries,
                "readings": self._readings,
                "state": self.state}
