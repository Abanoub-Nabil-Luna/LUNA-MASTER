# -*- coding: utf-8 -*-
"""تثبيت المحادثات في أعلى القائمة: حد أقصى للتثبيت، ترتيب
مستقر بالأحدث تثبيتًا، وإزالة الأقدم تلقائيًا عند التجاوز —
محلي 127.0.0.1 فقط، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple


class ConversationPinBoard:
    """لوحة تثبيت المحادثات بحد وسقف زمني اختياري."""

    def __init__(self, max_pins: int = 5):
        if max_pins < 1:
            raise ValueError("حد التثبيت موجب")
        self._max = max_pins
        self._pins: Dict[str, datetime] = {}

    def pin(self, conversation_id: str, now: datetime) -> Optional[str]:
        """تثبيت محادثة؛ يعيد معرف الأقدم المُزال تلقائيًا أو None."""
        if not conversation_id or not conversation_id.strip():
            raise ValueError("معرف المحادثة مطلوب")
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        self._pins[conversation_id] = now
        evicted = None
        while len(self._pins) > self._max:
            oldest = min(self._pins.items(), key=lambda kv: kv[1])[0]
            del self._pins[oldest]
            evicted = oldest
        return evicted

    def unpin(self, conversation_id: str) -> bool:
        """إزالة تثبيت؛ True إن كان مثبتًا."""
        if conversation_id in self._pins:
            del self._pins[conversation_id]
            return True
        return False

    def is_pinned(self, conversation_id: str) -> bool:
        return conversation_id in self._pins

    def ordered(self) -> List[Tuple[str, datetime]]:
        """المثبتة مرتبة: الأحدث تثبيتًا أولًا (ترتيب العرض)."""
        return sorted(self._pins.items(), key=lambda kv: kv[1], reverse=True)

    def ids_ordered(self) -> List[str]:
        return [cid for cid, _ in self.ordered()]

    def sort_key(self, conversation_id: str, base_index: int) -> Tuple[int, int]:
        """مفتاح ترتيب القائمة: المثبت (0، موقعه) ثم العادي (1، فهرسه)."""
        pinned_ids = self.ids_ordered()
        if conversation_id in pinned_ids:
            return (0, pinned_ids.index(conversation_id))
        return (1, base_index)

    def count(self) -> int:
        return len(self._pins)
