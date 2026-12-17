"""Bounded LIFO stack with honest overflow policy (pure).

A last-in-first-out stack with a fixed capacity and no silent behavior:
الدفع عند الامتلاء يرفض صراحةً بعدّاد، والطلع يعيد العنصر الأعلى أو None،
واللمحة بلا إزالة. الترتيب حتمي والحدود صارمة — بديل محصور لقوائم تنمو
بلا ضوابط داخل LUNA.

Design:
- push: True أو رفض capacity_full بعدّاد صادق؛
- pop/peek: None عند الفارغ (بلا استثناءات في المسار العادي)؛
- drain: تفريغ بترتيب الطلع الحتمي مع عدّ؛
- render_stack: عرض عربي حتمي من الأعلى للأسفل.
"""
from __future__ import annotations

from dataclasses import dataclass

_MAX_CAPACITY = 10_000


class StackError(ValueError):
    """خطأ استخدام المكدس: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass
class StackMetrics:
    """عدادات صادقة للمكدس."""

    pushed: int = 0
    popped: int = 0
    rejected: int = 0


class BoundedStack:
    """مكدس محدود السعة بسياسة فائض صريحة."""

    def __init__(self, capacity: int) -> None:
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1 or capacity > _MAX_CAPACITY:
            raise StackError("capacity_invalid", "السعة عدد صحيح بين 1 و " + str(_MAX_CAPACITY))
        self._capacity = capacity
        self._items: list[object] = []
        self.metrics = StackMetrics()

    def push(self, item: object) -> bool:
        """يدفع عنصرًا؛ يرفض عند الامتلاء بعدّاد صادق (بلا إسكات)."""
        if len(self._items) >= self._capacity:
            self.metrics.rejected += 1
            return False
        self._items.append(item)
        self.metrics.pushed += 1
        return True

    def pop(self) -> object | None:
        """يطلع العنصر الأعلى أو None عند الفارغ."""
        if not self._items:
            return None
        self.metrics.popped += 1
        return self._items.pop()

    def peek(self) -> object | None:
        """يلوح بالعنصر الأعلى بلا إزالة."""
        if not self._items:
            return None
        return self._items[-1]

    def drain(self) -> tuple[object, ...]:
        """يفريغ المكدس بترتيب الطلع الحتمي ويعيد ما طُلع."""
        drained: list[object] = []
        while self._items:
            drained.append(self._items.pop())
            self.metrics.popped += 1
        return tuple(drained)

    def items_top_first(self) -> tuple[object, ...]:
        """العناصر من الأعلى للأسفل (للعرض) بلا تعديل."""
        return tuple(reversed(self._items))

    def __len__(self) -> int:
        return len(self._items)

    @property
    def capacity(self) -> int:
        return self._capacity


def render_stack(stack: BoundedStack) -> str:
    """يرندر المكدس عربيًا بشكل حتمي من الأعلى للأسفل."""
    if not isinstance(stack, BoundedStack):
        raise StackError("stack_invalid", "المُرندَر يتطلب BoundedStack")
    lines = [
        "المكدس — عناصر: " + str(len(stack)) + "/" + str(stack.capacity)
        + " | دفع: " + str(stack.metrics.pushed)
        + " | طلع: " + str(stack.metrics.popped)
        + " | رفض: " + str(stack.metrics.rejected)
    ]
    for index, item in enumerate(stack.items_top_first(), start=1):
        lines.append("- " + str(index) + ": " + repr(item))
    return "\n".join(lines)


__all__ = [
    "StackError",
    "StackMetrics",
    "BoundedStack",
    "render_stack",
]
