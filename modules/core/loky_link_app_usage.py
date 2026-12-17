# -*- coding: utf-8 -*-
"""إحصاء استخدام التطبيق محليًا: جلسات استخدام (بدء/نهاية)
تُجمع يوميًا، مع سقف جلسة وحد تحذير اختياري وتقرير أسبوعي
مبسط — قياس محلي بحت 127.0.0.1، لا شبكة ولا تتبع خارجي.
نظام #21.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple


class AppUsageLedger:
    """دفتر جلسات الاستخدام اليومية."""

    def __init__(self, session_cap_minutes: int = 180,
                 daily_warn_minutes: Optional[int] = None):
        if session_cap_minutes < 1:
            raise ValueError("سقف الجلسة موجب")
        if daily_warn_minutes is not None and daily_warn_minutes < 1:
            raise ValueError("حد التحذير موجب")
        self._cap = session_cap_minutes
        self._warn = daily_warn_minutes
        self._daily: Dict[date, int] = {}   # اليوم → دقائق
        self._open: Optional[Tuple[datetime, date]] = None

    # ——— الجلسات ———

    def start_session(self, now: datetime) -> None:
        """بدء جلسة (إن لم تكن جلسة مفتوحة)."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if self._open is not None:
            raise RuntimeError("جلسة مفتوحة بالفعل")
        self._open = (now, now.date())

    def end_session(self, now: datetime) -> int:
        """إنهاء الجلسة: يضيف الدقائق (بسقف الجلسة) لليوم."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if self._open is None:
            raise RuntimeError("لا جلسة مفتوحة")
        started, start_day = self._open
        if now < started:
            raise ValueError("نهاية قبل البدء")
        minutes = int((now - started).total_seconds() // 60)
        minutes = min(minutes, self._cap)
        # تقسيم بسيط: كله لِيوم البدء (الجلسات النادرة عبر منتصف الليل مقبولة كذلك)
        self._daily[start_day] = self._daily.get(start_day, 0) + minutes
        self._open = None
        return minutes

    def has_open_session(self) -> bool:
        return self._open is not None

    # ——— التقارير ———

    def day_minutes(self, day: date) -> int:
        return self._daily.get(day, 0)

    def week_report(self, end_day: date) -> List[Tuple[date, int]]:
        """آخر 7 أيام منتهية بيوم end_day، بترتيب زمني."""
        out: List[Tuple[date, int]] = []
        for i in range(6, -1, -1):
            d = end_day - timedelta(days=i)
            out.append((d, self._daily.get(d, 0)))
        return out

    def week_total(self, end_day: date) -> int:
        return sum(m for _, m in self.week_report(end_day))

    def over_warning(self, day: date) -> bool:
        """هل تجاوز اليوم حد التحذير الاختياري؟"""
        if self._warn is None:
            return False
        return self.day_minutes(day) > self._warn

    def busiest_day(self, end_day: date) -> Optional[Tuple[date, int]]:
        """أكثر يوم نشاطًا في الأسبوع المنتهي بـ end_day."""
        rep = self.week_report(end_day)
        if all(m == 0 for _, m in rep):
            return None
        return max(rep, key=lambda kv: kv[1])

    def describe(self, end_day: date) -> str:
        """سطر وصف أسبوعي عربي قصير."""
        total = self.week_total(end_day)
        b = self.busiest_day(end_day)
        if b is None:
            return "لا استخدام مسجل هذا الأسبوع"
        return "أسبوعيًا: " + str(total) + " دقيقة — الأكثر: " + \
            str(b[1]) + " دقيقة"
