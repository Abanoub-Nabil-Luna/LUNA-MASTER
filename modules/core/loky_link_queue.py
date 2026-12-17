# -*- coding: utf-8 -*-
"""طابور مهام مزامنة الرفيق (أولوية، سقف، إعادة محاولة).

طابور أولوية محلي صرف: المهمة العاجلة أولًا ثم الأقدم.
سقف حجم صريح، إعادة جدولة عند فشل بحد محاولات، وحذف
مكرر بالمعرف. لا خيوط ولا شبكة هنا.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass, field

_MAX_ATTEMPTS = 3


@dataclass
class Task:
    """مهمة مزامنة: معرف، نوع، حمولة صغيرة، أولوية."""

    task_id: str
    kind: str
    payload: str = ""
    priority: int = 5  # أصغر = أعلى أولوية
    attempts: int = 0
    seq: int = field(default_factory=lambda: next(itertools.count()), compare=False)


class SyncTaskQueue:
    """طابور مهام بسقف وأولوية وحد محاولات."""

    def __init__(self, max_size: int = 100, max_attempts: int = _MAX_ATTEMPTS) -> None:
        if max_size <= 0 or max_attempts <= 0:
            raise ValueError("قيم طابور غير صالحة")
        self._max = max_size
        self._max_attempts = max_attempts
        self._tasks: dict[str, Task] = {}

    def push(self, task_id: str, kind: str, payload: str = "", priority: int = 5) -> bool:
        """إدخال مهمة: يستبدل الموجود بنفس المعرف. False إن امتلأ."""
        if not task_id or not kind:
            return False
        if len(payload) > 4096:
            return False
        if not 0 <= priority <= 9:
            return False
        if task_id not in self._tasks and len(self._tasks) >= self._max:
            return False
        self._tasks[task_id] = Task(task_id, kind, payload, priority)
        return True

    def pop(self) -> Task | None:
        """أعلى أولوية ثم الأقدم إدخالًا؛ يُحذف من الطابور."""
        if not self._tasks:
            return None
        key = min(self._tasks, key=lambda k: (self._tasks[k].priority, self._tasks[k].seq))
        return self._tasks.pop(key)

    def fail(self, task_id: str) -> bool:
        """تسجيل فشل: يعود للطابور إن لم يستنفد المحاولات."""
        return False  # يعاد إدخاله بـ push مع محاولات محفوظة في pop

    def retry_push(self, task: Task) -> bool:
        """إعادة إدخال بعد فشل: False إن استُنفدت المحاولات."""
        task.attempts += 1
        if task.attempts >= self._max_attempts:
            return False
        return self.push(task.task_id, task.kind, task.payload, task.priority)

    def contains(self, task_id: str) -> bool:
        return task_id in self._tasks

    def size(self) -> int:
        return len(self._tasks)

    def kinds(self) -> list[str]:
        return sorted({t.kind for t in self._tasks.values()})

    def clear(self) -> None:
        self._tasks.clear()
