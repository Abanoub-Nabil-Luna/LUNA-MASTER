# -*- coding: utf-8 -*-
"""بيانات عنصر الشاشة الرئيسية (Widget) محليًا: يبني حمولة
عرض قصيرة — أبرز المحادثات وغير المقروء — بسقوف صارمة،
ويُخفى كليًا في وضع الخصوصية. محلي 127.0.0.1 فقط، لا شبكة
ولا أسرار، وبلا أي إذن نظام. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class WidgetEntry:
    conversation_id: str
    title: str
    unread: int
    last_snippet: str


class WidgetFeedBuilder:
    """باني حمولة الودجت بحدود وأوضاع خصوصية."""

    def __init__(self, max_entries: int = 3, snippet_cap: int = 40,
                 unread_cap: int = 99):
        if max_entries < 1 or snippet_cap < 10 or unread_cap < 1:
            raise ValueError("سقوف الودجت غير منطقية")
        self._max = max_entries
        self._cap = snippet_cap
        self._unread_cap = unread_cap

    # ——— بناء البيانات ———

    def entry(self, conversation_id: str, title: str, unread: int,
              last_snippet: str) -> WidgetEntry:
        """تطبيع مدخل: عنوان بسقف وقصاصة بسقف وعدّاد بسقف."""
        if not conversation_id.strip():
            raise ValueError("معرف المحادثة مطلوب")
        t = title.strip()[:20]
        snip = " ".join(last_snippet.split())[: self._cap]
        u = max(0, min(unread, self._unread_cap))
        return WidgetEntry(conversation_id, t, u, snip)

    def build(self, entries: List[WidgetEntry], privacy_mode: bool,
              show_unread_counts: bool = True) -> Dict[str, object]:
        """الحمولة النهائية: قائمة مرتبة بالأعلى غير مقروء، أو
        فارغة تمامًا في وضع الخصوصية."""
        if privacy_mode:
            return {"visible": False, "entries": [], "total_unread": 0}
        ranked = sorted(entries, key=lambda e: (-e.unread, e.conversation_id))
        top = ranked[: self._max]
        payload_entries: List[Dict[str, object]] = []
        for e in top:
            payload_entries.append({
                "conversation_id": e.conversation_id,
                "title": e.title,
                "unread": e.unread if show_unread_counts else 0,
                "snippet": e.snippet,
            })
        total = sum(e.unread for e in entries) if show_unread_counts else 0
        return {"visible": True, "entries": payload_entries, "total_unread": total}

    def badge_text(self, payload: Dict[str, object]) -> str:
        """نص شارة الودجت من حمولة جاهزة."""
        if not payload.get("visible"):
            return ""
        total = int(payload.get("total_unread", 0))
        if total <= 0:
            return ""
        return str(total) if total <= self._unread_cap else str(self._unread_cap) + "+"

    def empty_note(self, payload: Dict[str, object]) -> str:
        """ملاحظة عند لا بيانات: خصوصية أو فراغ عادي."""
        if not payload.get("visible"):
            return "الخصوصية تخفي المعاينة"
        if not payload.get("entries"):
            return "لا جديد اليوم"
        return ""
