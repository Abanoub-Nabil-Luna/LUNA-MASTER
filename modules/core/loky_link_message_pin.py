# -*- coding: utf-8 -*-
"""فهرس الرسائل المثبتة محليًا (جانب الخادم المحلي): حد
ثلاثة لكل محادثة، الأحدث تثبيتًا أولًا، قصاصة عرض آمنة
بإسقاط الأسطر والفراغات الزائدة — محلي 127.0.0.1 فقط،
لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class PinnedMessage:
    message_id: str
    snippet: str
    pinned_at: int   # ميلي ثانية


class MessagePinIndex:
    """فهرس تثبيت الرسائل بمستوى محادثة."""

    def __init__(self, max_per_conversation: int = 3, snippet_cap: int = 60):
        if max_per_conversation < 1 or snippet_cap < 10:
            raise ValueError("حدود غير منطقية")
        self._max = max_per_conversation
        self._cap = snippet_cap
        self._pins: Dict[str, List[PinnedMessage]] = {}

    def _snippet(self, text: str) -> str:
        flat = " ".join(str(text).split())
        if len(flat) > self._cap:
            return flat[: self._cap - 1] + "…"
        return flat

    def pin(self, conversation_id: str, message_id: str,
            text: str, pinned_at_ms: int) -> Optional[PinnedMessage]:
        """تثبيت رسالة؛ يعيد الأقدم المُزال عند التجاوز أو None."""
        if not conversation_id.strip() or not message_id.strip():
            raise ValueError("معرفات مطلوبة")
        if pinned_at_ms < 0:
            raise ValueError("زمن سالب")
        lst = self._pins.setdefault(conversation_id, [])
        lst[:] = [p for p in lst if p.message_id != message_id]
        lst.insert(0, PinnedMessage(message_id, self._snippet(text), pinned_at_ms))
        evicted = None
        while len(lst) > self._max:
            evicted = lst.pop()
        return evicted

    def unpin(self, conversation_id: str, message_id: str) -> bool:
        """إزالة تثبيت؛ True إن كان مثبتًا."""
        lst = self._pins.get(conversation_id)
        if not lst:
            return False
        before = len(lst)
        lst[:] = [p for p in lst if p.message_id != message_id]
        return len(lst) < before

    def pinned(self, conversation_id: str) -> List[PinnedMessage]:
        """المثبتة بالترتيب المعروض (الأحدث أولًا)."""
        return list(self._pins.get(conversation_id, []))

    def is_pinned(self, conversation_id: str, message_id: str) -> bool:
        return any(p.message_id == message_id
                   for p in self._pins.get(conversation_id, []))

    def clear(self, conversation_id: str) -> int:
        """تفريغ تثبيت محادثة — يعيد عدد المحذوف."""
        lst = self._pins.pop(conversation_id, [])
        return len(lst)

    def total(self) -> int:
        return sum(len(v) for v in self._pins.values())
