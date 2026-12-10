# -*- coding: utf-8 -*-
"""LOKY-058 — خريطة تطور LOKY.

خط زمني للنظام يُبنى من أحداث موثقة (إصدارات، ميزات أُضيفت، قرارات
مالك) ويولّد: ملخصًا زمنيًا، عدّادًا شهريًا، وأطول سلسلة نمو متتالي
بأيام. يعمل على الأحداث المُمررة فقط، والساعة مُحقونة.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

EV_RELEASE = "release"
EV_FEATURE = "feature"
EV_DECISION = "decision"
EVENT_TYPES = {EV_RELEASE, EV_FEATURE, EV_DECISION}


@dataclass
class EvolutionEvent:
    """حدث تطور واحد موثق."""
    ts: float            # طابع زمني (ثوانٍ منذ الإبقاء)
    kind: str
    title: str
    detail: str = ""


@dataclass
class EvolutionMap:
    """الخريطة الناتجة: ملخص + عدادات + أطول سلسلة نمو."""
    total: int
    by_type: Dict[str, int]
    by_month: Dict[str, int]
    longest_growth_streak: int           # أطول أيام متتالية بحدث واحد على الأقل
    growth_streak_days: float
    first_event: Optional[str]
    last_event: Optional[str]


class EvolutionTracker:
    """متتبع التطور: تسجيل أحداث موثقة وتوليد الخريطة."""

    def __init__(self, now_fn: Optional[Callable[[], float]] = None) -> None:
        self._now = now_fn
        self._events: List[EvolutionEvent] = []

    def record(self, ts: Optional[float], kind: str, title: str, detail: str = "") -> EvolutionEvent:
        """تسجيل حدث. الطوابع يجب أن تكون غير متناقصة ترتيبًا (توثيق صادق)."""
        if kind not in EVENT_TYPES:
            raise ValueError(f"نوع حدث غير معروف: {kind}. المعروفة: {sorted(EVENT_TYPES)}")
        t = ts if ts is not None else (self._now() if self._now else None)
        if t is None:
            raise RuntimeError("لا طابع زمني ولا ساعة متاحة")
        if self._events and t < self._events[-1].ts:
            raise ValueError("الطوابع الزمنية يجب أن تكون مرتبة تصاعديًا")
        ev = EvolutionEvent(ts=t, kind=kind, title=title, detail=detail)
        self._events.append(ev)
        return ev

    def build_map(self) -> EvolutionMap:
        """بناء الخريطة الكاملة من الأحداث المسجلة."""
        by_type: Dict[str, int] = {}
        by_month: Dict[str, int] = {}
        for ev in self._events:
            by_type[ev.kind] = by_type.get(ev.kind, 0) + 1
            month = self._month_key(ev.ts)
            by_month[month] = by_month.get(month, 0) + 1
        streak_len, streak_days = self._longest_growth()
        return EvolutionMap(
            total=len(self._events),
            by_type=by_type,
            by_month=by_month,
            longest_growth_streak=streak_len,
            growth_streak_days=round(streak_days, 2),
            first_event=self._events[0].title if self._events else None,
            last_event=self._events[-1].title if self._events else None,
        )

    @staticmethod
    def _month_key(ts: float) -> str:
        """مفتاح شهر تقريبي (30 يومًا) من طابع الثواني — حتمي ومعلن."""
        return f"شهر_{int(ts // (30 * 86400)) + 1}"

    def _longest_growth(self) -> tuple:
        """أطول سلسلة أيام متتالية فيها حدث واحد على الأقل."""
        if not self._events:
            return 0, 0.0
        days = sorted({int(ev.ts // 86400) for ev in self._events})
        best_len, best_span = 1, 0.0
        cur_len, start = 1, days[0]
        for prev, cur in zip(days, days[1:]):
            if cur == prev + 1:
                cur_len += 1
            else:
                if cur_len > best_len:
                    best_len, best_span = cur_len, (prev - start + 1) * 86400
                cur_len, start = 1, cur
        if cur_len > best_len:
            best_len = cur_len
            best_span = (days[-1] - start + 1) * 86400
        return best_len, float(best_span)

    def events(self) -> List[EvolutionEvent]:
        return list(self._events)
