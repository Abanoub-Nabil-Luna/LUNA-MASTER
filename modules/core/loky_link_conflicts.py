# -*- coding: utf-8 -*-
"""سجل تعارضات مزامنة الرفيق (محلي صرف).

كل تعارض يُسجَّل بمفتاح (معرف، حقل) وقيمتي الطرفين وطابع.
حسم التعارض بقرار صريح (خادم/رفيق) ويُخزَّن لعرضه لاحقًا.
لا حسم تلقائي صامت — والمفتاح المكرر يُحدَّث لا يتضاعف.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ConflictEntry:
    """بند تعارض: قيم الطرفين وطابع أول اكتشاف وحسم اختياري."""

    item_id: str
    field_name: str
    server_value: str
    device_value: str
    detected_at: float
    resolution: str = ""  # "" | "server" | "device"
    resolved_at: float = 0.0


class ConflictRegistry:
    """سجل محصور للتعارضات غير المحسومة والمحسومة."""

    def __init__(self, max_entries: int = 200) -> None:
        if max_entries <= 0:
            raise ValueError("سقف سجل غير صالح")
        self._max = max_entries
        self._entries: dict[tuple[str, str], ConflictEntry] = {}

    @staticmethod
    def key(item_id: str, field_name: str) -> tuple[str, str]:
        return (item_id, field_name)

    def report(self, item_id: str, field_name: str, server_value: str, device_value: str, at: float) -> ConflictEntry:
        """تسجيل تعارض: المفتاح المكرر يُحدَّث بأحدث القيم."""
        if not item_id or not field_name:
            raise ValueError("معرف أو حقل فارغ")
        k = self.key(item_id, field_name)
        entry = self._entries.get(k)
        if entry is not None and entry.resolution:
            # معاد اكتشافه بعد حسم: نفتح تعارضًا جديدًا
            entry = None
        if entry is None:
            entry = ConflictEntry(item_id, field_name, server_value, device_value, at)
            self._entries[k] = entry
        else:
            entry.server_value = server_value
            entry.device_value = device_value
            entry.detected_at = at
        while len(self._entries) > self._max:
            oldest = min(self._entries, key=lambda kk: self._entries[kk].detected_at)
            del self._entries[oldest]
        return entry

    def resolve(self, item_id: str, field_name: str, use_server: bool, at: float) -> ConflictEntry | None:
        """حسم صريح بقرار. يفشل على غير موجود أو محسوم."""
        e = self._entries.get(self.key(item_id, field_name))
        if e is None or e.resolution:
            return None
        e.resolution = "server" if use_server else "device"
        e.resolved_at = at
        return e

    def unresolved(self) -> list[ConflictEntry]:
        return sorted(
            (e for e in self._entries.values() if not e.resolution),
            key=lambda e: e.detected_at,
        )

    def unresolved_count(self) -> int:
        return sum(1 for e in self._entries.values() if not e.resolution)

    def resolution_for(self, item_id: str, field_name: str) -> str:
        e = self._entries.get(self.key(item_id, field_name))
        return e.resolution if e else ""

    def size(self) -> int:
        return len(self._entries)
