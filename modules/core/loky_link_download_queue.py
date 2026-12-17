# -*- coding: utf-8 -*-
"""طابور التنزيلات المحلي: مهام تنزيل مرفقات بأولويات
محصورة (دفع مستخدم أولاً) وبالتوازي المحدود، مع إلغاء
وسقوف طابور — محلي 127.0.0.1 فقط، لا شبكة فعلية هنا
(جدولة وقرارات فقط). نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class DownloadTask:
    task_id: str
    attachment_id: str
    priority: int          # 0 = الأعلى
    bytes_total: int


class DownloadQueue:
    """طابور تنزيل بأولوية وتوازٍ محدود."""

    def __init__(self, max_parallel: int = 2, max_pending: int = 50):
        if max_parallel < 1 or max_pending < 1:
            raise ValueError("حدود موجبة")
        self._parallel = max_parallel
        self._pending_cap = max_pending
        self._pending: List[DownloadTask] = []
        self._running: Dict[str, DownloadTask] = {}
        self._done: Dict[str, str] = {}      # task_id → status
        self._next_id = 0

    def enqueue(self, attachment_id: str, priority: int,
                bytes_total: int, now_tick: int = 0) -> str:
        """إضافة مهمة؛ يعيد معرف المهمة أو يرفض عند الامتلاء."""
        if not attachment_id.strip():
            raise ValueError("معرف المرفق مطلوب")
        if priority < 0 or priority > 9:
            raise ValueError("الأولوية 0..9")
        if bytes_total <= 0:
            raise ValueError("حجم موجب")
        if len(self._pending) >= self._pending_cap:
            raise RuntimeError("الطابور ممتلئ")
        self._next_id += 1
        task = DownloadTask("t" + str(self._next_id).zfill(4),
                            attachment_id, priority, bytes_total)
        self._pending.append(task)
        # ترتيب: أولوية ثم أقدم إضافة
        self._pending.sort(key=lambda t: (t.priority, now_tick, t.task_id))
        return task.task_id

    def pump(self) -> List[str]:
        """تشغيل المهام التالية وفق التوازي — يعيد المعرفات المشغلة."""
        started: List[str] = []
        while len(self._running) < self._parallel and self._pending:
            t = self._pending.pop(0)
            self._running[t.task_id] = t
            started.append(t.task_id)
        return started

    def finish(self, task_id: str, ok: bool, note: str = "") -> bool:
        """إنهاء مهمة قيد التشغيل."""
        if task_id not in self._running:
            return False
        del self._running[task_id]
        self._done[task_id] = "ok" if ok else ("failed:" + note if note else "failed")
        return True

    def cancel(self, task_id: str) -> bool:
        """إلغاء مهمة منتظرة."""
        before = len(self._pending)
        self._pending = [t for t in self._pending if t.task_id != task_id]
        if len(self._pending) < before:
            self._done[task_id] = "cancelled"
            return True
        return False

    def pending_ids(self) -> List[str]:
        return [t.task_id for t in self._pending]

    def running_ids(self) -> List[str]:
        return sorted(self._running.keys())

    def status_of(self, task_id: str) -> Optional[str]:
        if task_id in self._running:
            return "running"
        return self._done.get(task_id)

    def progress_ratio(self, task_id: str, bytes_done: int) -> float:
        """نسبة تقدم مهمة قيد التشغيل."""
        if task_id not in self._running:
            raise KeyError("مهمة غير مشغلة")
        total = self._running[task_id].bytes_total
        if bytes_done < 0:
            raise ValueError("تقدم غير سالب")
        return min(1.0, bytes_done / total)
