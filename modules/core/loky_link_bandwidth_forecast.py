# -*- coding: utf-8 -*-
"""توقع استهلاك البيانات محليًا: من نوافذ استخدام سابقة
(بايت/يوم) يقدّر متوسطًا مرجّحًا بالحداثة ويحسب الاستهلاك
المتوقع الشهري، مع تحذير تجاوز حصة اختيارية — حساب محلي
بحت 127.0.0.1، لا شبكة ولا قياس فعلي من هنا. نظام #21.
"""
from __future__ import annotations

from typing import List, Optional, Tuple


class BandwidthForecaster:
    """متوسط مرجّح بالحداثة وتوقع شهري وتحذير حصة."""

    def __init__(self, recency_halflife_days: float = 3.0):
        if recency_halflife_days <= 0:
            raise ValueError("عمر النصف موجب")
        self._halflife = recency_halflife_days

    def weighted_average(self, daily_bytes: List[Tuple[int, int]]) -> Optional[float]:
        """(اليوم_النسبي، بايت) — اليوم 0 هو الأحدث؛ None بلا بيانات."""
        if not daily_bytes:
            return None
        decay = 0.5 ** (1.0 / self._halflife)
        num = 0.0
        den = 0.0
        for age, b in daily_bytes:
            if age < 0:
                raise ValueError("عمر غير سالب")
            if b < 0:
                raise ValueError("بايتات غير سالبة")
            w = decay ** age
            num += w * b
            den += w
        return num / den if den > 0 else None

    def monthly_projection(self, daily_bytes: List[Tuple[int, int]],
                           days: int = 30) -> Optional[int]:
        """الاستهلاك المتوقع لعدة أيام قادمة (بايت، صحيح)."""
        avg = self.weighted_average(daily_bytes)
        if avg is None:
            return None
        if days < 1:
            raise ValueError("عدد أيام موجب")
        return int(avg * days)

    def quota_warning(self, daily_bytes: List[Tuple[int, int]],
                      monthly_quota_bytes: int) -> Optional[str]:
        """تحذير نصي عند تجاوز متوقع للحصة الشهرية."""
        if monthly_quota_bytes <= 0:
            raise ValueError("حصة موجبة")
        proj = self.monthly_projection(daily_bytes)
        if proj is None:
            return None
        if proj > monthly_quota_bytes:
            over_pct = int(100 * (proj - monthly_quota_bytes) / monthly_quota_bytes)
            return "متوقع تجاوز الحصة بـ " + str(over_pct) + "%"
        return None

    def describe(self, daily_bytes: List[Tuple[int, int]]) -> str:
        """سطر وصف: متوسط يومي بالميغابايت."""
        avg = self.weighted_average(daily_bytes)
        if avg is None:
            return "لا بيانات كافية"
        return "متوسط يومي: " + ("%.1f" % (avg / (1024 * 1024))) + " ميجابايت"

    @staticmethod
    def trend(daily_bytes: List[Tuple[int, int]]) -> str:
        """اتجاه عام: صاعد/هابط/مستقر بمقارنة أول نصف بآخر نصف."""
        if len(daily_bytes) < 4:
            return "مستقر"
        vals = [b for _, b in sorted(daily_bytes, key=lambda t: t[0])]
        half = len(vals) // 2
        older = sum(vals[:half]) / half
        newer = sum(vals[half:]) / (len(vals) - half)
        if newer > older * 1.2:
            return "صاعد"
        if newer < older * 0.8:
            return "هابط"
        return "مستقر"
