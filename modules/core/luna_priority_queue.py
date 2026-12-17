"""Stable priority queue with exact tie-breaking and metrics (pure, bounded).

A priority queue where equal priorities come out in exact insertion order —
لا عشوائية خفية في التعادل — مع سقف سعة، مستويات أولوية ضمن معجم، وعدادات
صادقة (إدخال، خروج، رفض امتلاء). كل شيء حتمي وقابل لإعادة الإنتاج.

Design:
- الأولويات: high/normal/low فقط (معجم مغلق يمنع الزحام الرقمي)؛
- push: (أولوية، حمولة نصية) برقم تسلسل داخلي مضمون التفرد؛
- pop: الأعلى أولوية أولًا، ثم الأقدم إدخالًا — تعادل صارم؛
- peek/pending حتميان؛ السعة الكاملة ترفض push برمز capacity_full؛
- metrics: عدادات دقيقة + snapshot حتمي؛
- render_queue: عرض عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود ومعجم صريح.
_MAX_CAPACITY = 10_000
_MAX_PRIORITY_LABEL = 20
_MAX_PAYLOAD = 2_000
_PRIORITIES = {"high": 0, "normal": 1, "low": 2}


class PriorityQueueError(ValueError):
    """خطأ استخدام طابور الأولوية: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class QueueItem:
    """عنصر في الطابور: أولوية، حمولة، ورقم وصول داخلي للتعادل."""

    priority: str
    payload: str
    arrival: int

    @property
    def sort_key(self) -> tuple[int, int]:
        return (_PRIORITIES[self.priority], self.arrival)


class StablePriorityQueue:
    """طابور أولوية مستقر: التعادل بترتيب الإدخال تمامًا."""

    def __init__(self, capacity: int = 1000) -> None:
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1 or capacity > _MAX_CAPACITY:
            raise PriorityQueueError("capacity_invalid", "السعة عدد صحيح بين 1 و " + str(_MAX_CAPACITY))
        self._capacity = capacity
        self._items: list[QueueItem] = []
        self._arrival = 0
        self.pushed = 0
        self.popped = 0
        self.rejected = 0

    # -- داخلية ------------------------------------------------------------------

    def _index_of_best(self) -> int:
        best = 0
        for index in range(1, len(self._items)):
            if self._items[index].sort_key < self._items[best].sort_key:
                best = index
        return best

    # -- العمليات -----------------------------------------------------------------

    def push(self, priority: str, payload: str) -> bool:
        """يدخل عنصرًا؛ يعيد True أو يرفض عند الامتلاء (بعدّاد صادق)."""
        if priority not in _PRIORITIES:
            raise PriorityQueueError("priority_invalid", "الأولوية خارج المعجم: " + str(priority))
        if not isinstance(payload, str) or not payload.strip() or len(payload) > _MAX_PAYLOAD:
            raise PriorityQueueError("payload_invalid", "الحمولة نص غير فارغ ضمن السقف")
        if len(self._items) >= self._capacity:
            self.rejected += 1
            return False
        item = QueueItem(priority=priority, payload=payload.strip(), arrival=self._arrival)
        self._arrival += 1
        self._items.append(item)
        self.pushed += 1
        return True

    def pop(self) -> QueueItem | None:
        """يخرج الأعلى أولوية ثم الأقدم إدخالًا؛ فارغ يعيد None."""
        if not self._items:
            return None
        best = self._index_of_best()
        item = self._items.pop(best)
        self.popped += 1
        return item

    def peek(self) -> QueueItem | None:
        """يلوح بأعلى عنصر بلا إخراج."""
        if not self._items:
            return None
        return self._items[self._index_of_best()]

    def pending(self) -> tuple[QueueItem, ...]:
        """العناصر المعلقة بترتيب الخروج المتوقع حتميًا."""
        return tuple(sorted(self._items, key=lambda item: item.sort_key))

    def __len__(self) -> int:
        return len(self._items)

    def metrics_snapshot(self) -> dict[str, int]:
        """لقطة عدادات حتمية."""
        return {
            "pushed": self.pushed,
            "popped": self.popped,
            "rejected": self.rejected,
            "pending": len(self._items),
        }


def render_queue(queue: StablePriorityQueue) -> str:
    """يرندر الطابور عربيًا بشكل حتمي بترتيب الخروج المتوقع."""
    if not isinstance(queue, StablePriorityQueue):
        raise PriorityQueueError("queue_invalid", "المُرندَر يتطلب StablePriorityQueue")
    pending = queue.pending()
    lines = [
        "طابور الأولوية — معلق: " + str(len(pending))
        + " | دخول: " + str(queue.pushed)
        + " | خروج: " + str(queue.popped)
        + " | رفض: " + str(queue.rejected)
    ]
    for item in pending:
        lines.append("- [" + item.priority + "] " + item.payload)
    return "\n".join(lines)


__all__ = [
    "PriorityQueueError",
    "QueueItem",
    "StablePriorityQueue",
    "render_queue",
]
