# -*- coding: utf-8 -*-
"""طابور التصدير (S-ADJ) — مهام بترتيب أولوية وأوزان.

تصدير التقارير يتزامن؛ هذا الطابور يرتّب مهام التصدير
(أولوية، حجم مقدر) ويقدم التالي بحقن أوزان عادلة ضد
الجوع (starvation counter) — بلا ساعة ولا I/O.

العقد:
- المهمة: معرف فريد، أولوية (1=أعلى … 9)، حجم مقدر (بايت ≥0).
- العرض: score = priority*100 - min(waited, 50) (انتظار يرفع الفرصة).
- الغائب/المكرر ⇒ خطأ صريح؛ الإلغاء يزيل بأمان.
- الحتمية: كسر التعادل بمعرف المهمة.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["ExportQueue", "ExportTask", "QueueError", "MAX_WAIT_BONUS"]


MAX_WAIT_BONUS = 50


class QueueError(ValueError):
    """طابور تصدير تالف — رسائل عربية."""


@dataclass(frozen=True)
class ExportTask:
    """مهمة تصدير: معرف وأولوية وحجم."""

    task_id: str
    priority: int
    estimated_bytes: int

    def to_dict(self) -> "dict":
        return {"id": self.task_id, "priority": self.priority,
                "bytes": self.estimated_bytes}


class ExportQueue:
    """طابور أولوية عادل — حتمي بالكامل."""

    def __init__(self) -> None:
        self._tasks: "dict" = {}
        self._waited: "dict" = {}
        self._order: "list" = []

    def add(self, task_id: object, priority: object, estimated_bytes: object = 0) -> ExportTask:
        """يضيف مهمة — المكرر يرفض صراحة."""
        if not isinstance(task_id, str) or not task_id.strip():
            raise QueueError(f"معرف المهمة مطلوب: {task_id!r}")
        if task_id in self._tasks:
            raise QueueError(f"مهمة مكررة: {task_id}")
        if not isinstance(priority, int) or isinstance(priority, bool) or not (1 <= priority <= 9):
            raise QueueError(f"الأولوية بين 1 و9: {priority!r}")
        if not isinstance(estimated_bytes, int) or isinstance(estimated_bytes, bool) or estimated_bytes < 0:
            raise QueueError(f"الحجم المقدر غير سالب: {estimated_bytes!r}")
        task = ExportTask(task_id.strip(), priority, estimated_bytes)
        self._tasks[task.task_id] = task
        self._waited[task.task_id] = 0
        self._order.append(task.task_id)
        return task

    def _score(self, task_id: str) -> "tuple":
        """درجة العرض: أولوية منخفضة أفضل + مكافأة انتظار."""
        task = self._tasks[task_id]
        bonus = min(self._waited[task_id], MAX_WAIT_BONUS)
        return (task.priority * 100 - bonus, task_id)

    def next(self) -> ExportTask:
        """المهمة التالية: أعلى عدالة — فارغ ⇒ خطأ صريح."""
        if not self._order:
            raise QueueError("الطابور فارغ")
        for task_id in self._order:
            self._waited[task_id] = min(self._waited[task_id] + 1, MAX_WAIT_BONUS)
        best_id = min(self._order, key=self._score)
        self._order.remove(best_id)
        task = self._tasks.pop(best_id)
        self._waited.pop(best_id)
        return task

    def cancel(self, task_id: object) -> ExportTask:
        """يلغي مهمة — الغائب يرفض."""
        if not isinstance(task_id, str) or task_id not in self._tasks:
            raise QueueError(f"مهمة غائبة: {task_id!r}")
        self._order.remove(task_id)
        task = self._tasks.pop(task_id)
        self._waited.pop(task_id)
        return task

    def bump_wait(self) -> "None":
        """يعمم رفع عدادات الانتظار بلا عرض (دورة إحصاء)."""
        for task_id in self._order:
            self._waited[task_id] = min(self._waited[task_id] + 1, MAX_WAIT_BONUS)

    def pending(self) -> "list":
        """المهام بالترتيب المقدم — حتمي."""
        return [self._tasks[task_id].to_dict()
                for task_id in sorted(self._order, key=self._score)]

    def count(self) -> int:
        return len(self._order)
