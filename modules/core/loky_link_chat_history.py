# -*- coding: utf-8 -*-
"""تقسيم سجل المحادثات إلى صفحات — النظام #21 (محلي فقط).

ترتيب زمني، صفحات بحجم ثابت، مؤشرات prev/next، ولا تُحمّل
الصفحة كاملة أبدًا. كل شيء على قائمة ممررة كوسيط.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

DEFAULT_PAGE = 50
MAX_PAGE = 200


class ChatHistoryPager:
    """مؤشر صفحات فوق قائمة رسائل مرتبة زمنيًا."""

    def __init__(self, messages: List[Dict[str, Any]], page_size: int = DEFAULT_PAGE):
        if page_size <= 0:
            page_size = DEFAULT_PAGE
        self._messages = sorted(messages, key=lambda m: self._ts(m))
        self.page_size = min(page_size, MAX_PAGE)
        self.total = len(self._messages)
        self.pages = max(1, (self.total + self.page_size - 1) // self.page_size)
        self.current = 0

    @staticmethod
    def _ts(m: Dict[str, Any]) -> int:
        try:
            return int(m.get("ts", 0))
        except (TypeError, ValueError):
            return 0

    def page(self, number: Optional[int] = None) -> Dict[str, Any]:
        """إرجاع صفحة: رسائلها ومؤشرات التنقل.

        رقم خارج النطاق يُقص إلى حدود صالحة.
        """
        n = self.current if number is None else number
        n = max(0, min(n, self.pages - 1))
        self.current = n
        start = n * self.page_size
        chunk = self._messages[start:start + self.page_size]
        return {
            "page": n,
            "pages": self.pages,
            "total": self.total,
            "has_prev": n > 0,
            "has_next": n < self.pages - 1,
            "items": chunk,
        }

    def next(self) -> Optional[Dict[str, Any]]:
        if self.current < self.pages - 1:
            return self.page(self.current + 1)
        return None

    def prev(self) -> Optional[Dict[str, Any]]:
        if self.current > 0:
            return self.page(self.current - 1)
        return None

    def jump_to_message(self, msg_id: Any) -> Dict[str, Any]:
        """الانتقال إلى الصفحة التي فيها رسالة بمعرّف معين."""
        for i, m in enumerate(self._messages):
            if m.get("id") == msg_id:
                return self.page(i // self.page_size)
        return self.page(0)
