# -*- coding: utf-8 -*-
"""دفتر ذاكرة الوسائط المؤقتة محليًا (LRU بميزانية بايت):
إدخالات مع أحجام وأزمنة وصول، إخلاء الأقدم استخدامًا حتى
الالتزام بالميزانية، وإحصاءات — محلي 127.0.0.1 فقط، لا شبكة
ولا أسرار، ولا حذف لملفات حقيقية هنا (قرارات فقط). نظام #21.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Tuple


class MediaCacheLedger:
    """دفتر LRU بالبايت لملفات الوسائط المؤقتة."""

    def __init__(self, budget_bytes: int = 200 * 1024 * 1024):
        if budget_bytes < 1024:
            raise ValueError("الميزانية معقولة على الأقل (1KB)")
        self._budget = budget_bytes
        # المعرف → (الحجم، عدّاد وصول تراكمي)
        self._entries: Dict[str, Tuple[int, int]] = {}
        self._clock = 0

    def used_bytes(self) -> int:
        return sum(size for size, _ in self._entries.values())

    def put(self, entry_id: str, size_bytes: int) -> List[str]:
        """تسجيل إدخال (أو تحديثه) وإخلاء ما يلزم — يعيد المحذوف."""
        if not entry_id.strip():
            raise ValueError("معرف الإدخال مطلوب")
        if size_bytes <= 0:
            raise ValueError("حجم موجب")
        if size_bytes > self._budget:
            raise ValueError("إدخال أكبر من الميزانية كليًا")
        self._clock += 1
        self._entries.pop(entry_id, None)  # تحديث = عدّ وصول جديد
        self._entries[entry_id] = (size_bytes, self._clock)
        return self._evict()

    def touch(self, entry_id: str) -> bool:
        """إحالة استخدام ترفع ترتيب البقاء."""
        if entry_id not in self._entries:
            return False
        self._clock += 1
        size, _ = self._entries[entry_id]
        self._entries[entry_id] = (size, self._clock)
        return True

    def remove(self, entry_id: str) -> int:
        """حذف صريح — يعيد الحجم المحرر."""
        if entry_id in self._entries:
            size, _ = self._entries.pop(entry_id)
            return size
        return 0

    def _evict(self) -> List[str]:
        """إخلاء الأقدم وصولًا حتى تحت الميزانية."""
        evicted: List[str] = []
        while self.used_bytes() > self._budget:
            victim = min(self._entries.items(),
                         key=lambda kv: (kv[1][1], kv[0]))[0]
            self.remove(victim)
            evicted.append(victim)
        return evicted

    def evict_older_than(self, tick_threshold: int) -> List[str]:
        """إخلاء كل ما لم يُحال منذ عتبة عدّاد (تنظيف دوري)."""
        victims = [eid for eid, (_, t) in self._entries.items()
                   if t < tick_threshold]
        for eid in victims:
            self.remove(eid)
        return victims

    def stats(self) -> Dict[str, int]:
        """لقطة إحصاء: إدخالات، مستعمل، متاح."""
        used = self.used_bytes()
        return {
            "entries": len(self._entries),
            "used_bytes": used,
            "free_bytes": self._budget - used,
        }
