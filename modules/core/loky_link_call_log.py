# -*- coding: utf-8 -*-
"""فهرس سجل المكالمات المحلي (جانب الخادم): إدخالات
واردة/صادرة/فائتة مع مدد، تجميع باليوم، كشف سلاسل المكالمات
المتكررة، وسطر ملخص عربي — محلي 127.0.0.1 فقط، لا شبكة
ولا اتصال فعلي من هنا. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class CallEntry:
    conversation_id: str
    kind: str            # incoming | outgoing | missed
    duration_sec: int
    at: datetime


class CallLogIndex:
    """فهرس مكالمات بتجميع يومي وسلاسل فائتة."""

    def __init__(self):
        self._entries: List[CallEntry] = []
        self._ids: set = set()

    def add(self, conversation_id: str, kind: str, duration_sec: int,
            at: datetime) -> bool:
        """تسجيل مكالمة؛ يرفض نوعًا غير معروف أو فائتة بمدة."""
        if not conversation_id.strip():
            raise ValueError("معرف المحادثة مطلوب")
        if kind not in ("incoming", "outgoing", "missed"):
            raise ValueError("نوع غير معروف: " + kind)
        if duration_sec < 0:
            raise ValueError("مدة غير سالبة")
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if kind == "missed" and duration_sec > 0:
            return False
        self._entries.append(CallEntry(conversation_id, kind, duration_sec, at))
        return True

    def by_day(self, day: date) -> List[CallEntry]:
        """إدخالات يوم معين مرتبة زمنيًا."""
        out = [e for e in self._entries if e.at.date() == day]
        return sorted(out, key=lambda e: e.at)

    def totals(self) -> Dict[str, int]:
        """عدد المكالمات لكل نوع."""
        t: Dict[str, int] = {"incoming": 0, "outgoing": 0, "missed": 0}
        for e in self._entries:
            t[e.kind] += 1
        return t

    def minutes_total(self) -> int:
        """إجمالي الدقائق المنجزة (فائتة = 0)."""
        return sum(e.duration_sec for e in self._entries if e.kind != "missed") // 60

    def missed_streak(self, conversation_id: str, until: datetime) -> int:
        """سلسلة المكالمات الفائتة الأخيرة المتصلة لمحادثة."""
        if until.tzinfo is None:
            until = until.replace(tzinfo=timezone.utc)
        streak = 0
        for e in sorted((x for x in self._entries
                         if x.conversation_id == conversation_id and x.at <= until),
                        key=lambda e: e.at, reverse=True):
            if e.kind == "missed":
                streak += 1
            else:
                break
        return streak

    def should_suggest_callback(self, conversation_id: str, until: datetime,
                                threshold: int = 3) -> bool:
        """اقتراح «معاودة اتصال» عند سلسلة فائتة طويلة."""
        return self.missed_streak(conversation_id, until) >= threshold

    def summary_line(self) -> str:
        """سطر ملخص عربي."""
        t = self.totals()
        return (str(len(self._entries)) + " مكالمات (فائتة: " + str(t["missed"]) +
                ") — " + str(self.minutes_total()) + " دقيقة")

    def count(self) -> int:
        return len(self._entries)

    def clear(self) -> int:
        n = len(self._entries)
        self._entries.clear()
        return n
