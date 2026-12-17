# -*- coding: utf-8 -*-
"""طابور إشعارات محلي — النظام #21 (بلا شبكة).

إشعارات بأولويات، دمج المكررات، سعة قصوى مع إسقاط
الأدنى أولوية، وصرف دفعة للعرض. كل شيء في الذاكرة.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

PRIORITY_ORDER = {"urgent": 0, "normal": 1, "low": 2}
MAX_QUEUE = 50


class NotificationQueue:
    """طابور بترتيب أولوية ثم زمن وصول."""

    def __init__(self, capacity: int = MAX_QUEUE):
        if not isinstance(capacity, int) or capacity < 1 or capacity > 500:
            raise ValueError("السعة 1..500")
        self.capacity = capacity
        self._items: List[Dict[str, Any]] = []
        self._seq = 0

    def push(self, notif_id: str, title: str, priority: str = "normal",
             group_key: Optional[str] = None) -> Dict[str, Any]:
        """إضافة إشعار؛ المكرر بنفس group_key يُدمج (عدّاد +1).

        عند الامتلاء يُسقط الأدنى أولوية الأقدم.
        """
        prio = priority if priority in PRIORITY_ORDER else "normal"
        self._seq += 1
        if group_key:
            for it in self._items:
                if it.get("group_key") == group_key:
                    it["count"] += 1
                    it["title"] = title or it["title"]
                    return dict(it)
        item = {
            "id": notif_id, "title": (title or "")[:100], "priority": prio,
            "group_key": group_key, "count": 1, "seq": self._seq,
        }
        self._items.append(item)
        self._enforce_capacity()
        return dict(item)

    def _enforce_capacity(self) -> None:
        while len(self._items) > self.capacity:
            worst = max(self._items,
                        key=lambda i: (PRIORITY_ORDER[i["priority"]], i["seq"]))
            self._items.remove(worst)

    def drain(self, limit: int = 10) -> List[Dict[str, Any]]:
        """صرف أعلى الأولوية للعرض، بإزالتها من الطابور."""
        if limit <= 0:
            return []
        self._items.sort(key=lambda i: (PRIORITY_ORDER[i["priority"]], i["seq"]))
        take = self._items[:limit]
        self._items = self._items[limit:]
        return [dict(t) for t in take]

    def pending(self) -> int:
        return len(self._items)

    def clear(self) -> None:
        self._items.clear()
