# -*- coding: utf-8 -*-
"""نافذة صيانة أسبوعية للخادم المحلي.

نافذة (يوم أسبوع، ساعة بداية، مدة دقائق) تُؤجل فيها المزامنة
الثقيلة، مع استثناء المهام الملحّة. قرار مغلق من طابع زمني
(دقائق منذ منتصف ليل اليوم + رقم يوم أسبوع 0=الاثنين).
"""

from __future__ import annotations

from dataclasses import dataclass

_WEEK_MINUTES = 7 * 1440


@dataclass(frozen=True)
class MaintenanceWindow:
    """نافذة صيانة: يوم أسبوع (0=الاثنين)، بداية بالدقيقة، مدة."""

    weekday: int          # 0..6
    start_minute: int     # 0..1439
    duration_minutes: int # 1..720

    def validate(self) -> None:
        if not 0 <= self.weekday <= 6:
            raise ValueError("يوم أسبوع خارج النطاق")
        if not 0 <= self.start_minute < 1440:
            raise ValueError("بداية خارج اليوم")
        if not 1 <= self.duration_minutes <= 720:
            raise ValueError("مدة خارج النطاق")


class MaintenanceScheduler:
    """مجدول نوافذ صيانة (حتى 3) مع قرارات تأجيل."""

    def __init__(self, windows: list[MaintenanceWindow] | None = None) -> None:
        self._windows: list[MaintenanceWindow] = []
        for w in (windows or []):
            w.validate()
            self._windows.append(w)
        if len(self._windows) > 3:
            raise ValueError("أكثر من 3 نوافذ")

    def in_window(self, week_minute: int) -> MaintenanceWindow | None:
        """هل اللحظة (دقائق منذ بداية الاثنين 0..10079) داخل نافذة؟"""
        if not 0 <= week_minute < _WEEK_MINUTES:
            raise ValueError("لحظة أسبوعية خارج النطاق")
        day = week_minute // 1440
        minute = week_minute % 1440
        for w in self._windows:
            if w.weekday != day:
                continue
            end = w.start_minute + w.duration_minutes
            if w.start_minute <= minute < end:
                return w
        return None

    def defer_task(self, week_minute: int, urgent: bool) -> tuple[bool, str]:
        """قرار مهمة: (مؤجلة، سبب). الملحّة تمر دائمًا."""
        w = self.in_window(week_minute)
        if w is None:
            return False, "خارج نافذة الصيانة"
        if urgent:
            return False, "مهمة ملحّة تتجاوز الصيانة"
        return True, "داخل نافذة الصيانة"

    def minutes_until_window(self, week_minute: int) -> int | None:
        """أقرب مسافة دقائق لأي نافذة (حلقة أسبوعية). None بلا نوافذ."""
        if not self._windows:
            return None
        best: int | None = None
        for w in self._windows:
            target = w.weekday * 1440 + w.start_minute
            diff = (target - week_minute) % _WEEK_MINUTES
            if best is None or diff < best:
                best = diff
        return best

    def windows_count(self) -> int:
        return len(self._windows)
