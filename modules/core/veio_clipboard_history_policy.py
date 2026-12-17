# -*- coding: utf-8 -*-
"""سياسة تاريخ الحافظة (S-ADJ) — ماذا يُحفظ في تاريخ اللصق.

تاريخ الحافظة ميزة مفيدة وخطر تسريب؛ هذه السياسة تحكم ما يدخل
التاريخ: مدة الاحتفاظ، سقف العناصر، وإبعاد الأسرار (كشفها بنفس
أنماط حارس الحافظة) — حتمية بلا I/O.

العقد:
- قرار: keep (يدخل التاريخ) / drop (لا يدخل) / evict (يُطرد القديم).
- السر والنص الفارغ والعنصر فوق السقف الحجمي ⇒ drop دائمًا.
- الإخلاء: عند تجاوز سقف العدد، الأقدم يُطرد حتى الرجوع للسقف.
- الطوابع من الخارج — لا ساعة داخلية.
"""
from __future__ import annotations

from dataclasses import dataclass

from modules.core.veio_event_query import parse_ts

__all__ = ["HistoryPolicy", "HistoryDecision", "MAX_ITEMS_DEFAULT", "MAX_ITEM_BYTES"]

MAX_ITEMS_DEFAULT = 50
MAX_ITEM_BYTES = 1_000_000
_SECRET_MARKERS = ("api_key", "password", "bearer ", "-----begin", "akia")


class HistoryPolicy:
    """سياسة تاريخ حافظة: حدود مهيأة وقرارات حتمية."""

    def __init__(self, max_items: int = MAX_ITEMS_DEFAULT,
                 max_item_bytes: int = MAX_ITEM_BYTES,
                 retention_seconds: int = 86_400) -> None:
        if not isinstance(max_items, int) or isinstance(max_items, bool) or not (1 <= max_items <= 1000):
            raise ValueError(f"سقف العناصر بين 1 و1000: {max_items!r}")
        if not isinstance(max_item_bytes, int) or isinstance(max_item_bytes, bool) or max_item_bytes < 1:
            raise ValueError(f"سقف حجم العنصر غير صالح: {max_item_bytes!r}")
        if not isinstance(retention_seconds, int) or isinstance(retention_seconds, bool) or retention_seconds < 60:
            raise ValueError(f"مدة الاحتفاظ ≥ 60 ثانية: {retention_seconds!r}")
        self._max_items = max_items
        self._max_item_bytes = max_item_bytes
        self._retention = retention_seconds

    def decide(self, text: object) -> "dict":
        """قرار إدخال عنصر واحد: keep أو drop مع السبب."""
        if not isinstance(text, str):
            raise ValueError("العنصر نص")
        if not text.strip():
            return {"action": "drop", "reason": "نص فارغ"}
        lowered = text.lower()
        for marker in _SECRET_MARKERS:
            if marker in lowered:
                return {"action": "drop", "reason": f"يبدو سرًا ({marker.strip()})"}
        if len(text.encode("utf-8")) > self._max_item_bytes:
            return {"action": "drop", "reason": "أكبر من سقف الحجم"}
        return {"action": "keep", "reason": ""}

    def evict(self, entries: "list", now_iso: str) -> "dict":
        """يخلّص التاريخ: المنتهي زمنًا ثم الزائد عددًا — حتمي."""
        now = parse_ts(now_iso)
        if now is None:
            raise ValueError(f"طابع الآن غير صالح: {now_iso!r}")
        kept: "list" = []
        expired: "list" = []
        for entry in entries:
            if not isinstance(entry, dict) or "ts" not in entry:
                raise ValueError("عنصر تاريخ بلا طابع")
            stamp = parse_ts(entry["ts"])
            if stamp is None:
                raise ValueError(f"طابع عنصر غير صالح: {entry['ts']!r}")
            age = (now - stamp).total_seconds()
            if age >= self._retention:
                expired.append(entry)
            else:
                kept.append(entry)
        overflow: "list" = []
        while len(kept) > self._max_items:
            overflow.append(kept.pop(0))  # الأقدم أولًا
        return {"kept": kept, "expired": expired, "overflow": overflow}


@dataclass(frozen=True)
class HistoryDecision:
    """قرار مسمّى للسجل."""

    action: str
    reason: str

    def to_dict(self) -> "dict":
        return {"action": self.action, "reason": self.reason}
