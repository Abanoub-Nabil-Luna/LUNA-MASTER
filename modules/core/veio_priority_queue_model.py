# -*- coding: utf-8 -*-
"""طابور أولوية نموذجي (S-ADJ) — جدولة مهام بالأولوية حتميًا.

الخلفية تشغّل مهام متزاحمة؛ هذا الطابور النموذجي يرتّبها بالأولوية
ثم أقدمية الطابع ثم الاسم — بلا كومة عشوائية وبلا ساعة داخلية،
ويمنع التكرار الصامت — كل شيء قابل للفحص.

العقد:
- المهمة: {name, priority 0 (أعلى) إلى 9، ts}.
- الإخراج: pop يعيد الأعلى أولوية ثم الأقدم ثم الاسم تصاعديًا.
- اسم مكرر ⇒ خطأ صريح؛ اسم فارغ أو أولوية خارج المدى ⇒ خطأ.
-peek لا يُخرج؛ snapshot يعيد الترتيب الكامل.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Mapping

from modules.core.veio_event_query import parse_ts

__all__ = ["QueueError", "QueuedTask", "PriorityQueueModel", "MIN_PRIORITY", "MAX_PRIORITY"]

MIN_PRIORITY, MAX_PRIORITY = 0, 9


class QueueError(ValueError):
    """مهمة طابور غير صالحة — رسائل عربية."""


@dataclass(frozen=True)
class QueuedTask:
    """مهمة في الطابور: اسم + أولوية + طابع دخول."""

    name: str
    priority: int
    ts: str

    def sort_key(self) -> "tuple":
        return (self.priority, self.ts, self.name)

    def to_dict(self) -> "dict":
        return {"name": self.name, "priority": self.priority, "ts": self.ts}


class PriorityQueueModel:
    """طابور نموذجي بترتيب حتمي — يفحص عند الإدخال."""

    def __init__(self) -> None:
        self._tasks: "dict" = {}

    def push(self, task: Mapping) -> QueuedTask:
        """يدخل مهمة — الاسم المكرر يرفض صراحة."""
        if not isinstance(task, Mapping):
            raise QueueError("المهمة ليست خريطة")
        name = str(task.get("name", "")).strip()
        if not name:
            raise QueueError("المهمة بلا اسم")
        priority = task.get("priority", 5)
        if not isinstance(priority, int) or isinstance(priority, bool) or not (MIN_PRIORITY <= priority <= MAX_PRIORITY):
            raise QueueError(f"الأولوية بين {MIN_PRIORITY} و{MAX_PRIORITY}: {priority!r}")
        ts = str(task.get("ts", "")).strip()
        if parse_ts(ts) is None:
            raise QueueError(f"طابع الدخول غير صالح: {ts!r}")
        if name in self._tasks:
            raise QueueError(f"مهمة مكررة: {name}")
        queued = QueuedTask(name=name, priority=priority, ts=ts)
        self._tasks[name] = queued
        return queued

    def pop(self) -> QueuedTask:
        """يخرج الأعلى أولوية — الطابور الفارغ يرفض (لا None صامت)."""
        if not self._tasks:
            raise QueueError("الطابور فارغ")
        next_task = min(self._tasks.values(), key=lambda task: task.sort_key())
        del self._tasks[next_task.name]
        return next_task

    def peek(self) -> QueuedTask:
        """ينظر دون إخراج — الفارغ يرفض."""
        if not self._tasks:
            raise QueueError("الطابور فارغ")
        return min(self._tasks.values(), key=lambda task: task.sort_key())

    def snapshot(self) -> "list":
        """الترتيب الكامل الحالي — حتمي."""
        return [task.to_dict() for task in
                sorted(self._tasks.values(), key=lambda task: task.sort_key())]

    def remove(self, name: str) -> QueuedTask:
        """يحذف مهمة بالاسم — الغائب يرفض."""
        name = str(name).strip()
        if name not in self._tasks:
            raise QueueError(f"مهمة غائبة: {name!r}")
        task = self._tasks.pop(name)
        return task

    def __len__(self) -> int:
        return len(self._tasks)


def drain(queue: PriorityQueueModel, limit: int = 0) -> "list":
    """يفرّغ الطابور (أول limit مهمة) — يعيد الأسماء بالترتيب."""
    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 0:
        raise QueueError(f"حد غير صالح: {limit!r}")
    drained: "list" = []
    while len(queue) and (limit == 0 or len(drained) < limit):
        drained.append(queue.pop().name)
    return drained
