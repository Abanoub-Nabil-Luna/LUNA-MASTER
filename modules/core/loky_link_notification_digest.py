# -*- coding: utf-8 -*-
"""ملخص الإشعارات المؤجلة محليًا: بدل تنبيه لكل رسالة يُجمَّع
في بطاقة واحدة لكل نافذة زمنية — تجميع حسب المحادثة بسقوف،
حذف المكرر، وسطر عنوان عربي. محلي 127.0.0.1 فقط، بلا شبكة
ولا إشعارات فعلية من هنا. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class PendingPing:
    conversation_id: str
    message_id: str
    at: datetime
    body_snippet: str


class NotificationDigester:
    """مجمّع تنبيهات مؤجلة إلى بطاقة ملخص لكل نافذة."""

    def __init__(self, window_minutes: int = 15,
                 max_conversations: int = 5,
                 snippet_cap: int = 50):
        if window_minutes < 1 or max_conversations < 1 or snippet_cap < 10:
            raise ValueError("حدود غير منطقية")
        self._window = timedelta(minutes=window_minutes)
        self._max_conv = max_conversations
        self._cap = snippet_cap
        self._items: List[PendingPing] = []

    def _clean(self, snippet: str) -> str:
        flat = " ".join(str(snippet).split())
        return flat[: self._cap] if len(flat) <= self._cap else flat[: self._cap - 1] + "…"

    # ——— الإدخال ———

    def add(self, conversation_id: str, message_id: str,
            at: datetime, snippet: str) -> bool:
        """إضافة تنبيه مؤجل؛ يرفض المكرر (نفس الرسالة)."""
        if not conversation_id.strip() or not message_id.strip():
            raise ValueError("معرفات مطلوبة")
        if at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        if any(p.message_id == message_id for p in self._items):
            return False
        self._items.append(PendingPing(conversation_id, message_id, at, self._clean(snippet)))
        return True

    def count(self) -> int:
        return len(self._items)

    # ——— التجميع ———

    def window_start(self, now: datetime) -> datetime:
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        return now - self._window

    def grouped(self, now: datetime) -> List[Tuple[str, int, str]]:
        """(محادثة، عدد، آخر قصاصة) للنافذة الحالية، مرتبة بالأكثر."""
        start = self.window_start(now)
        by_conv: Dict[str, List[PendingPing]] = {}
        for p in self._items:
            if p.at >= start:
                by_conv.setdefault(p.conversation_id, []).append(p)
        out: List[Tuple[str, int, str]] = []
        for cid, lst in by_conv.items():
            lst.sort(key=lambda p: p.at)
            out.append((cid, len(lst), lst[-1].body_snippet))
        out.sort(key=lambda t: (-t[1], t[0]))
        return out[: self._max_conv]

    def dropped_overflow(self, now: datetime) -> int:
        """محادثات خارج السقف في النافذة (تظهر كـ«وأخرى»)."""
        start = self.window_start(now)
        by_conv = {p.conversation_id for p in self._items if p.at >= start}
        return max(0, len(by_conv) - self._max_conv)

    def headline(self, now: datetime) -> str:
        """عنوان البطاقة: «3 رسائل جديدة في محادثتين خلال 15 دقيقة»."""
        start = self.window_start(now)
        fresh = [p for p in self._items if p.at >= start]
        convs = len({p.conversation_id for p in fresh})
        if not fresh:
            return "لا جديد"
        return (str(len(fresh)) + " رسالة جديدة في " + str(convs) +
                " محادثة خلال 15 دقيقة")

    def flush(self) -> int:
        """مسح المجمّع بعد عرض البطاقة — يعيد المحذوف."""
        n = len(self._items)
        self._items.clear()
        return n
