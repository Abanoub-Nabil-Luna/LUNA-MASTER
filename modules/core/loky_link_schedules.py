# -*- coding: utf-8 -*-
"""جداول النوافذ الزمنية للخادم (companion schedules).

يدير نوافذ زمنية مسماة (مثل "نافذة النسخ الاحتياطي الليلية"،
"نافذة الراحة") يستفسر عنها العميل عبر النبضة. القرار مغلق:
داخل النافذة/خارجها + دقائق الانتظار. بلا خيوط ولا مؤقتات —
حساب لحظي بالساعة المحقونة.
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional, Tuple


def _hm_to_minutes(h: int, m: int = 0) -> int:
    return h * 60 + m


class ScheduleWindow:
    """نافذة يومية واحدة. تعبر منتصف الليل مسموحة (23:00→07:00)."""

    def __init__(self, name: str, from_minute: int, to_minute: int, days: Optional[List[int]] = None):
        if not name or not name.replace("_", "").isalnum():
            raise ValueError("اسم النافذة أبجدي رقمي وشرطات سفلية فقط")
        if not (0 <= from_minute <= 1439) or not (0 <= to_minute <= 1439):
            raise ValueError("الدقائق 0..1439")
        if from_minute == to_minute:
            raise ValueError("نافذة صفرية مرفوضة")
        days = list(days) if days is not None else list(range(7))
        if not days or not all(0 <= d <= 6 for d in days):
            raise ValueError("الأيام 0..6")
        self.name = name
        self.from_minute = from_minute
        self.to_minute = to_minute
        self.days = sorted(set(days))

    def crosses_midnight(self) -> bool:
        return self.from_minute > self.to_minute

    def contains(self, minute_of_day: int, day_of_week: int) -> bool:
        if day_of_week not in self.days:
            return False
        if self.crosses_midnight():
            return minute_of_day >= self.from_minute or minute_of_day < self.to_minute
        return self.from_minute <= minute_of_day < self.to_minute

    def minutes_until_open(self, minute_of_day: int) -> int:
        if self.contains(minute_of_day, self.days[0] if self.days else 0):
            return 0
        if self.crosses_midnight():
            diff = self.from_minute - minute_of_day
            return diff if diff > 0 else diff + 1440
        diff = self.from_minute - minute_of_day
        return diff if diff > 0 else diff + 1440

    def describe(self) -> str:
        def hm(m: int) -> str:
            return f"{m // 60:02d}:{m % 60:02d}"
        days_txt = "كل الأيام" if len(self.days) == 7 else "أيام " + ",".join(str(d) for d in self.days)
        return f"{self.name}: من {hm(self.from_minute)} إلى {hm(self.to_minute)} — {days_txt}"


class ScheduleRegistry:
    """سجل نوافذ مسماة. الاسم الوحيد مفتاح؛ التحديث يستبدل."""

    def __init__(self, now=time.time):
        self._windows: Dict[str, ScheduleWindow] = {}
        self._now = now

    def upsert(self, window: ScheduleWindow) -> None:
        self._windows[window.name] = window

    def remove(self, name: str) -> bool:
        return self._windows.pop(name, None) is not None

    def names(self) -> List[str]:
        return sorted(self._windows.keys())

    def get(self, name: str) -> Optional[ScheduleWindow]:
        return self._windows.get(name)

    def evaluate(self, name: str, at_ts: Optional[float] = None) -> Dict[str, Any]:
        """قرار لحظي: داخل النافذة؟ وكم دقيقة للفتح عند الإغلاق."""
        w = self._windows.get(name)
        if w is None:
            return {"ok": False, "error": "نافذة غير معروفة", "inside": False, "minutes_until_open": None}
        ts = at_ts if at_ts is not None else self._now()
        lt = time.localtime(ts)
        minute_of_day = lt.tm_hour * 60 + lt.tm_min
        # tm_wday: الاثنين=0 — نفس اصطلاحنا.
        day = lt.tm_wday
        inside = w.contains(minute_of_day, day)
        wait = 0 if inside else w.minutes_until_open(minute_of_day)
        return {
            "ok": True,
            "window": name,
            "inside": inside,
            "minutes_until_open": None if inside else wait,
        }

    def describe_all(self) -> List[str]:
        return [w.describe() for w in self._windows.values()]


def default_registry(now=time.time) -> ScheduleRegistry:
    """نوافذ افتراضية معقولة: نسخ ليلي 02:00→05:00، راحة إشعارات 23:00→07:00."""
    reg = ScheduleRegistry(now=now)
    reg.upsert(ScheduleWindow("nightly_backup", _hm_to_minutes(2), _hm_to_minutes(5)))
    reg.upsert(ScheduleWindow("notifications_rest", _hm_to_minutes(23), _hm_to_minutes(7)))
    return reg
