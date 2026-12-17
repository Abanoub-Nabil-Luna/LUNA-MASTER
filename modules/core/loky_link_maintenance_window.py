# -*- coding: utf-8 -*-
"""نوافذ صيانة محلية — النظام #21 (محلي فقط).

تحديد نوافذ زمنية أسبوعية للمهام الثقيلة، التحقق من وقوع
لحظة داخل نافذة، وأقرب نافذة قادمة. لا شبكة ولا مؤقتات.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

# الأيام 0=الاثنين .. 6=الأحد (نمط ISO)
DAY_MINUTES = 24 * 60
WEEK_MINUTES = 7 * DAY_MINUTES


class MaintenanceWindows:
    """نوافذ (يوم البدء، دقيقة البدء، المدة بالدقائق)."""

    def __init__(self) -> None:
        self._windows: List[Dict[str, int]] = []

    def add_window(self, start_day: int, start_minute: int,
                   duration_minutes: int) -> Dict[str, int]:
        """إضافة نافذة بعد التحقق من الحدود.

        المدة 15..720 دقيقة. تُعاد النافذة المخزنة.
        """
        if start_day not in range(7):
            raise ValueError("يوم خارج 0..6")
        if start_minute not in range(DAY_MINUTES):
            raise ValueError("دقيقة البدء خارج 0..1439")
        if not 15 <= duration_minutes <= 720:
            raise ValueError("المدة يجب أن تكون 15..720 دقيقة")
        w = {"day": start_day, "minute": start_minute, "duration": duration_minutes}
        self._windows.append(w)
        return dict(w)

    def windows(self) -> List[Dict[str, int]]:
        return [dict(w) for w in self._windows]

    @staticmethod
    def _abs_minute(day: int, minute: int) -> int:
        return day * DAY_MINUTES + minute

    def contains(self, day: int, minute: int) -> bool:
        """هل اللحظة داخل أي نافذة؟ النوافذ قد تعبر منتصف اليوم."""
        if day not in range(7) or minute not in range(DAY_MINUTES):
            return False
        t = self._abs_minute(day, minute)
        for w in self._windows:
            start = self._abs_minute(w["day"], w["minute"])
            end = start + w["duration"]
            # تدوير أسبوعي: قد تعبر النافذة إلى الأسبوع التالي
            for shift in (0, WEEK_MINUTES):
                if start + shift <= t < end + shift:
                    return True
        return False

    def next_window_start(self, day: int, minute: int) -> Optional[Dict[str, int]]:
        """أقرب نافذة تبدأ بعد اللحظة الممررة (دورانيًا)."""
        if not self._windows:
            return None
        t = self._abs_minute(day, minute)
        best_w, best_delta = None, None
        for w in self._windows:
            start = self._abs_minute(w["day"], w["minute"])
            delta = (start - t) % WEEK_MINUTES
            if delta == 0:
                delta = WEEK_MINUTES  # نفس اللحظة تُعد أسبوعًا قادمًا
            if best_delta is None or delta < best_delta:
                best_w, best_delta = w, delta
        return dict(best_w) if best_w else None
