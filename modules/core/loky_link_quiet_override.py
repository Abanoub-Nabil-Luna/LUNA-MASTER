# -*- coding: utf-8 -*-
"""تجاوز ساعات السكون (جانب الخادم المحلي): منح محادثة تجاوزًا
مؤقتًا لسكون الإشعارات العام بحد ساعات، وقرار «هل يُسمح
بالتنبيه» مع تنظيف المنتهي — محلي 127.0.0.1 فقط، بلا شبكة
ولا إشعارات فعلية من هنا. نظام #21.
"""
from __future__ import annotations

from typing import Dict, Optional, Tuple

HOUR_MS = 3_600_000


class QuietOverrideBoard:
    """لوحة تجاوزات السكون لكل محادثة."""

    def __init__(self, max_override_hours: int = 8):
        if not (1 <= max_override_hours <= 72):
            raise ValueError("حد تجاوز معقول")
        self._max_hours = max_override_hours
        self._grants: Dict[str, int] = {}

    def grant(self, conversation_id: str, hours: int, now_ms: int) -> Optional[int]:
        """منح تجاوز؛ None إن تجاوز الحد."""
        if not conversation_id.strip():
            raise ValueError("معرف المحادثة مطلوب")
        if hours <= 0:
            raise ValueError("ساعات موجبة")
        if now_ms < 0:
            raise ValueError("زمن سالب")
        if hours > self._max_hours:
            return None
        until = now_ms + hours * HOUR_MS
        self._grants[conversation_id] = until
        return until

    def should_notify(self, conversation_id: str,
                      in_global_quiet: bool, now_ms: int) -> bool:
        """القرار النهائي للتنبيه."""
        if not in_global_quiet:
            return True
        until = self._grants.get(conversation_id)
        if until is None:
            return False
        if now_ms >= until:
            del self._grants[conversation_id]
            return False
        return True

    def revoke(self, conversation_id: str) -> bool:
        return self._grants.pop(conversation_id, None) is not None

    def status_text(self, conversation_id: str, now_ms: int) -> str:
        """نص الحالة في إعدادات المحادثة."""
        until = self._grants.get(conversation_id)
        if until is None or now_ms >= until:
            return "خاضعة للسكون العام"
        hours = (until - now_ms) // HOUR_MS
        return "متجاوزة لمدة " + str(hours) + " ساعة"

    def active_count(self, now_ms: int) -> int:
        return sum(1 for t in self._grants.values() if t > now_ms)

    def prune(self, now_ms: int) -> int:
        """تنظيف المنتهي — يعيد عدد المحذوف."""
        stale = [cid for cid, t in self._grants.items() if now_ms >= t]
        for cid in stale:
            del self._grants[cid]
        return len(stale)
