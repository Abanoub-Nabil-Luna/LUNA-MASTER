# -*- coding: utf-8 -*-
"""مدير سجل البحث (S-ADJ) — سجل استعلامات بمسح انتقائي وحد أدنى.

سجل البحث حساس؛ هذا المدير يخزنه بترتيب زمني معلن، يمنع تكرار
الاستعلام المتتالي، ويسمح بمسح انتقائي (استعلام واحد / كل / أقدم
من طابع) — حتمي من الطوابع الممرّة وبلا I/O.

العقد:
- الإدخال: {query, ts} — الاستعلام الفارغ يرفض؛ التكرار المتتالي (نفس النص المطبّع) يتجاهل.
- التطبيع: تطويق الفراغات وخفض الحالة — «سعر  البيتكوين» = «سعر البيتكوين».
- المسح: clear_one (بالنص المطبّع) / clear_all / clear_before(ts).
- السقف 500؛ الفائض يُقص من الأقدم ويُحصى.
"""
from __future__ import annotations

from modules.core.veio_event_query import parse_ts

__all__ = ["HistoryManager", "MAX_HISTORY", "MIN_LIMIT"]

MAX_HISTORY = 500
MIN_LIMIT = 5


class HistoryError(ValueError):
    """سجل بحث غير صالح — رسائل عربية."""


def normalize_query(query: object) -> str:
    """تطبيع استعلام: فراغات مطوية وحالة خفضة."""
    if not isinstance(query, str):
        raise HistoryError("الاستعلام نص")
    return " ".join(query.split()).lower()


class HistoryManager:
    """سجل بحث محدود: إدخال وبحث ومسح انتقائي — حتمي."""

    def __init__(self, limit: int = MAX_HISTORY) -> None:
        if not isinstance(limit, int) or isinstance(limit, bool) or not (MIN_LIMIT <= limit <= MAX_HISTORY):
            raise HistoryError(f"السقف بين {MIN_LIMIT} و{MAX_HISTORY}: {limit!r}")
        self._limit = limit
        self._entries: "list" = []  # الأقدم أولًا
        self._trimmed = 0

    def add(self, query: object, ts: str) -> "dict":
        """يدخل استعلامًا — التكرار المتتالي يُتجاهل والفائض يقص."""
        normalized = normalize_query(query)
        if not normalized:
            raise HistoryError("الاستعلام فارغ بعد التطبيع")
        if parse_ts(ts) is None:
            raise HistoryError(f"الطابع غير صالح: {ts!r}")
        if self._entries and self._entries[-1]["query"] == normalized:
            return {"added": False, "reason": "تكرار متتالٍ", "size": len(self._entries)}
        self._entries.append({"query": normalized, "ts": ts})
        while len(self._entries) > self._limit:
            self._entries.pop(0)
            self._trimmed += 1
        return {"added": True, "reason": "", "size": len(self._entries)}

    def search(self, prefix: object) -> "list":
        """بحث بالبادئة المطبّعة — الأحدث أولًا."""
        needle = normalize_query(prefix)
        if not needle:
            raise HistoryError("بادئة فارغة")
        matches = [entry for entry in self._entries if entry["query"].startswith(needle)]
        return [dict(entry) for entry in reversed(matches)]

    def clear_one(self, query: object) -> int:
        """يمسح كل التطابقات المطبّعة لاستعلام — يعيد عدد المحذوف."""
        normalized = normalize_query(query)
        if not normalized:
            raise HistoryError("استعلام فارغ")
        before = len(self._entries)
        self._entries = [entry for entry in self._entries if entry["query"] != normalized]
        return before - len(self._entries)

    def clear_before(self, ts: str) -> int:
        """يمسح ما أقدم من طابع — يعيد عدد المحذوف."""
        stamp = parse_ts(ts)
        if stamp is None:
            raise HistoryError(f"الطابع غير صالح: {ts!r}")
        before = len(self._entries)
        self._entries = [entry for entry in self._entries
                         if parse_ts(entry["ts"]) is not None
                         and (parse_ts(entry["ts"]) - stamp).total_seconds() >= 0]
        return before - len(self._entries)

    def clear_all(self) -> int:
        count = len(self._entries)
        self._entries.clear()
        return count

    def snapshot(self) -> "list":
        return [dict(entry) for entry in self._entries]

    def trimmed_count(self) -> int:
        return self._trimmed
