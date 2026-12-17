# -*- coding: utf-8 -*-
"""ملخص «يكتبون الآن» (جانب الخادم المحلي): تجميع أحداث
الكتابة الواردة إلى حالة نشطة بانتهاء زمني، نص عربي مختصر
بسقف أسماء، وتنظيف تلقائي — محلي 127.0.0.1 فقط، بلا شبكة
ولا أحداث فعلية من هنا. نظام #21.
"""
from __future__ import annotations

from collections import OrderedDict
from typing import Dict, List, Optional


class TypingSummary:
    """حالة الكتابة النشطة لكل محادثة."""

    def __init__(self, timeout_ms: int = 6_000, display_cap: int = 2):
        if timeout_ms <= 0 or not (1 <= display_cap <= 5):
            raise ValueError("حدود غير منطقية")
        self._timeout = timeout_ms
        self._cap = display_cap
        # محادثة → (اسم → آخر ظاهر)
        self._rooms: Dict[str, "OrderedDict[str, int]"] = {}

    def on_event(self, conversation_id: str, name: str, now_ms: int) -> None:
        """حدث كتابة من مستخدم في محادثة."""
        if not conversation_id.strip() or not name.strip():
            raise ValueError("معرفات مطلوبة")
        if now_ms < 0:
            raise ValueError("زمن سالب")
        room = self._rooms.setdefault(conversation_id, OrderedDict())
        room.pop(name, None)
        room[name] = now_ms

    def _active(self, conversation_id: str, now_ms: int) -> List[str]:
        room = self._rooms.get(conversation_id)
        if not room:
            return []
        stale = [n for n, t in room.items() if now_ms - t > self._timeout]
        for n in stale:
            del room[n]
        return list(room.keys())

    def active_names(self, conversation_id: str, now_ms: int) -> List[str]:
        return self._active(conversation_id, now_ms)

    def bubble_text(self, conversation_id: str, now_ms: int) -> Optional[str]:
        """«أحمد يكتب» / «أحمد وسارة يكتبون» / «أحمد و2 آخرون يكتبون»."""
        names = self._active(conversation_id, now_ms)
        if not names:
            return None
        if len(names) <= self._cap:
            joined = " و".join(names)
            return joined + (" يكتب" if len(names) == 1 else " يكتبون")
        head = " و".join(names[: self._cap])
        return head + " و" + str(len(names) - self._cap) + " آخرون يكتبون"

    def clear_room(self, conversation_id: str) -> int:
        """مسح محادثة (عند إغلاقها) — يعيد عدد الأسماء."""
        room = self._rooms.pop(conversation_id, None)
        return len(room) if room else 0

    def active_rooms(self, now_ms: int) -> int:
        """عدد المحادثات ذات كتابة نشطة الآن."""
        return sum(1 for cid in self._rooms if self._active(cid, now_ms))
