# -*- coding: utf-8 -*-
"""سجل بحث محلي — النظام #21 (محلي فقط).

سجل استعلامات البحث: تسجيل مع حصر، تكرار يرفع الترتيب،
أشهر الاستعلامات، وتصفير. بلا شبكة ولا تسريب نصوص.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

MAX_ENTRIES = 200
MAX_QUERY_LEN = 100


class SearchHistoryError(ValueError):
    """خطأ تحقق في سجل البحث."""


class SearchHistory:
    """سجل استعلامات بعدّادات بترتيب شيوع."""

    def __init__(self, capacity: int = MAX_ENTRIES):
        if not isinstance(capacity, int) or not 10 <= capacity <= 1000:
            raise SearchHistoryError("السعة 10..1000")
        self.capacity = capacity
        self._counts: Dict[str, int] = {}
        self._last: Dict[str, int] = {}

    def _clean(self, query: Any) -> Optional[str]:
        if not isinstance(query, str):
            return None
        q = " ".join(query.split()).strip()
        if not q or len(q) > MAX_QUERY_LEN:
            return None
        return q

    def record(self, query: Any, ts: int) -> bool:
        """تسجيل استعلام نظيف؛ الفارغ/الطويل يُهمَل."""
        q = self._clean(query)
        if q is None:
            return False
        self._counts[q] = self._counts.get(q, 0) + 1
        self._last[q] = int(ts)
        if len(self._counts) > self.capacity:
            victim = min(self._counts.items(), key=lambda kv: (kv[1], self._last[kv[0]]))[0]
            del self._counts[victim]
            del self._last[victim]
        return True

    def count(self, query: str) -> int:
        q = self._clean(query)
        return self._counts.get(q or "", 0)

    def popular(self, limit: int = 5) -> List[str]:
        """أشهر الاستعلامات (عددًا) ثم الأحدث."""
        if limit <= 0:
            return []
        ordered = sorted(self._counts.items(),
                         key=lambda kv: (-kv[1], -self._last[kv[0]]))
        return [q for q, _ in ordered[:limit]]

    def recent(self, limit: int = 5) -> List[str]:
        """أحدث الاستعلامات المسجلة."""
        if limit <= 0:
            return []
        ordered = sorted(self._last.items(), key=lambda kv: -kv[1])
        return [q for q, _ in ordered[:limit]]

    def forget(self, query: str) -> bool:
        """حذف استعلام من السجل."""
        q = self._clean(query)
        if q and q in self._counts:
            del self._counts[q]
            del self._last[q]
            return True
        return False

    def clear(self) -> None:
        self._counts.clear()
        self._last.clear()

    def size(self) -> int:
        return len(self._counts)
