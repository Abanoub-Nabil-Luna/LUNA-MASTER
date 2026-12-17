# -*- coding: utf-8 -*-
"""طابور أولويات محدود للطلبات مع إلغاء تعاوني — نظام #3 (agent_orchestrator).

البند الناقص من سجل التدقيق: «طوابير أولويات وإلغاء تعاوني للطلبات
المدعومة». الاستمرارية بعد التعطل موجودة في agent_task_lifecycle.py
(سجل أحداث append-only مع استرجاع)، والإلغاء على مستوى دورة الحياة
موجود أيضًا؛ هذه الوحدة تكمل الطبقة الناقصة:

- أولويات 1..9 (1 أعلى) مع FIFO داخل الأولوية نفسها — heapq قياسي.
- fail-closed: طابور ممتلئ يرفض بدل الإسقاط الصامت، وأولوية/معرف
  غير صالح يرفض عند الإدخال.
- إلغاء تعاوني: cancel يوسم الطلب؛ dequeue يتخطى الموسوم، والعامل
  يفحص is_cancelled قبل التنفيذ — لا مقاطعة قسرية ولا خيوط هنا.
- طبقة نقية بلا شبكة ولا أقراص — قابلة للاختبار 100%.
"""
from __future__ import annotations

import heapq
import itertools
import threading
from typing import Any


class PriorityQueueError(ValueError):
    """إدخال غير صالح أو عملية لا تنطبق على حالة الطابور."""


MIN_PRIORITY = 1
MAX_PRIORITY = 9


class AgentPriorityQueue:
    """طابور أولويات محدود بخيوط آمنة وإلغاء تعاوني للطلبات."""

    def __init__(self, max_size: int = 200):
        try:
            size = int(max_size)
        except (TypeError, ValueError):
            raise PriorityQueueError('حجم الطابور يجب أن يكون عددًا.') from None
        if size < 1:
            raise PriorityQueueError('حجم الطابور يجب أن يكون 1 على الأقل.')
        self._max_size = size
        self._heap: list[tuple[int, int, str, Any]] = []
        self._counter = itertools.count()
        self._lock = threading.RLock()
        self._cancelled: set[str] = set()
        self._cancelled_total = 0

    def enqueue(self, request_id: str, priority: int, payload: Any = None) -> int:
        """يضيف طلبًا ويعيد العمق الحالي؛ يرفض التكرار والفاسد والامتلاء."""
        rid = str(request_id).strip()
        if not rid or len(rid) > 200:
            raise PriorityQueueError('معرف الطلب مطلوب (حتى 200 محرف).')
        try:
            level = int(priority)
        except (TypeError, ValueError):
            raise PriorityQueueError('الأولوية يجب أن تكون عددًا صحيحًا.') from None
        if not MIN_PRIORITY <= level <= MAX_PRIORITY:
            raise PriorityQueueError(f'الأولوية بين {MIN_PRIORITY} و{MAX_PRIORITY}.')
        with self._lock:
            if rid in self._cancelled:
                raise PriorityQueueError(f'الطلب ملغى سابقًا: {rid}')
            for _, _, existing, _payload in self._heap:
                if existing == rid:
                    raise PriorityQueueError(f'معرف الطلب مكرر: {rid}')
            if len(self._heap) >= self._max_size:
                raise PriorityQueueError('الطابور ممتلئ — الرفض صريح بلا إسقاط صامت.')
            heapq.heappush(self._heap, (level, next(self._counter), rid, payload))
            return len(self._heap)

    def dequeue(self) -> tuple[str, int, Any] | None:
        """يسحب أعلى أولوية غير ملغاة؛ يتخطى الموسوم ويعيد None إن فرغ."""
        with self._lock:
            while self._heap:
                level, _order, rid, payload = heapq.heappop(self._heap)
                if rid in self._cancelled:
                    self._cancelled.discard(rid)
                    continue
                return rid, level, payload
            return None

    def cancel(self, request_id: str) -> bool:
        """إلغاء تعاوني: يوسم الطلب (قائمًا أو منسحبًا) ويعيد True إن وُجد."""
        rid = str(request_id).strip()
        if not rid:
            raise PriorityQueueError('معرف الطلب مطلوب للإلغاء.')
        with self._lock:
            pending = any(existing == rid for _, _, existing, _payload in self._heap)
            if rid in self._cancelled or pending:
                if rid not in self._cancelled:
                    self._cancelled.add(rid)
                    self._cancelled_total += 1
                return True
            return False

    def is_cancelled(self, request_id: str) -> bool:
        """يفحصه العامل قبل التنفيذ — العقد التعاوني للإلغاء بعد السحب."""
        with self._lock:
            return str(request_id).strip() in self._cancelled

    def contains(self, request_id: str) -> bool:
        """هل الطلب منتظر في الطابور الآن؟ (يمنع الإدخال المزدوج من مستهلكين متعددين)"""
        rid = str(request_id).strip()
        with self._lock:
            return any(existing == rid for _, _, existing, _payload in self._heap)

    def pending_ids(self) -> list[str]:
        """معرفات الطلبات المنتظرة بترتيب السحب (الأعلى أولوية أولًا) — للعرض والحالة."""
        with self._lock:
            return [rid for _level, _order, rid, _payload in sorted(self._heap)]

    def depth(self) -> int:
        with self._lock:
            return len(self._heap)

    def stats(self) -> dict[str, int]:
        with self._lock:
            return {'depth': len(self._heap), 'max_size': self._max_size,
                    'cancelled_total': self._cancelled_total}


__all__ = [
    "AgentPriorityQueue",
    "PriorityQueueError",
    "MIN_PRIORITY",
    "MAX_PRIORITY",
]
