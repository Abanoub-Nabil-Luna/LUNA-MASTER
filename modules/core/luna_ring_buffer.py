"""Bounded ring buffer for live event logs (pure, overwrite-oldest).

A fixed-capacity circular buffer for recent events: الإدخال بعد الامتلاء
يستبدل الأقدم حتمًا (سياسة موثقة لا مفاجأة)، والقراءة الحتمية تعيد من
الأقدم إلى الأحدث، مع عدادات صادقة (مقبول، مستبدل، مستبعد بالمسح) ومسح
محدد بالنطاق. كل شيء حتمي وقابل لإعادة الإنتاج.

Design:
- RingBuffer: سعة ثابتة، إدخال (طابع، رسالة)، ومسح الواجهة الحتمية؛
- snapshot(limit): أحدث N بترتيب زمني تصاعدي — لا انقلاب مفاجئ؛
- clear_before(cutoff): مسح ما قبل طابع معين بعدّاد دقيق؛
- metrics: مقبول/مستبدل/مسوح + نسبة الامتلاء كسر مختزل؛
- render_buffer: عرض عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_CAPACITY = 5_000
_MAX_MESSAGE = 500


class RingBufferError(ValueError):
    """خطأ استخدام المخزن الحلقي: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class RingEvent:
    """حدث واحد: طابع زمني ورسالة غير فارغة."""

    at_ms: int
    message: str

    def __post_init__(self) -> None:
        if not isinstance(self.at_ms, int) or isinstance(self.at_ms, bool) or self.at_ms < 0:
            raise RingBufferError("time_invalid", "الطابع الزمني عدد مللي غير سالب")
        if not isinstance(self.message, str) or not self.message.strip() or len(self.message) > _MAX_MESSAGE:
            raise RingBufferError("message_invalid", "الرسالة نص غير فارغ ضمن السقف")


@dataclass
class RingMetrics:
    """عدادات صادقة للمخزن الحلقي."""

    accepted: int = 0
    replaced: int = 0
    cleared: int = 0


class RingBuffer:
    """مخزن حلقي ثابت السعة: الأحدث يبقى والأقدم يُستبدل."""

    def __init__(self, capacity: int) -> None:
        if not isinstance(capacity, int) or isinstance(capacity, bool) or capacity < 1 or capacity > _MAX_CAPACITY:
            raise RingBufferError("capacity_invalid", "السعة عدد صحيح بين 1 و " + str(_MAX_CAPACITY))
        self._capacity = capacity
        self._events: list[RingEvent] = []
        self.metrics = RingMetrics()

    # -- الإدخال ------------------------------------------------------------------

    def append(self, event: RingEvent) -> None:
        """يُلحق حدثًا؛ بعد الامتلاء يستبدل الأقدم بعدّاد صادق."""
        if not isinstance(event, RingEvent):
            raise RingBufferError("event_invalid", "الإلحاق يتطلب RingEvent")
        if len(self._events) >= self._capacity:
            del self._events[0]
            self.metrics.replaced += 1
        self._events.append(event)
        self.metrics.accepted += 1

    # -- القراءة ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._events)

    def snapshot(self, limit: int | None = None) -> tuple[RingEvent, ...]:
        """أحدث الأحداث بترتيب زمني تصاعدي حتمي (limit ضمن الحجم)."""
        if limit is not None and (not isinstance(limit, int) or isinstance(limit, bool) or limit < 0):
            raise RingBufferError("limit_invalid", "الحد عدد صحيح غير سالب أو None")
        items = self._events if limit is None else self._events[-limit:]
        return tuple(items)

    def events_between(self, from_ms: int, to_ms: int) -> tuple[RingEvent, ...]:
        """أحداث نطاق [من، إلى) بترتيب الإدخال، بتحقق حدود."""
        for name, value in (("from_ms", from_ms), ("to_ms", to_ms)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise RingBufferError(name + "_invalid", name + " عدد مللي غير سالب")
        if to_ms < from_ms:
            raise RingBufferError("range_inverted", "نهاية النطاق لا تسبق بدايته")
        return tuple(event for event in self._events if from_ms <= event.at_ms < to_ms)

    def clear_before(self, cutoff_ms: int) -> int:
        """يمسح ما قبل طابع معين ويعيد العدد المسوح بدقة."""
        if not isinstance(cutoff_ms, int) or isinstance(cutoff_ms, bool) or cutoff_ms < 0:
            raise RingBufferError("cutoff_invalid", "الحد عدد مللي غير سالب")
        kept = [event for event in self._events if event.at_ms >= cutoff_ms]
        removed = len(self._events) - len(kept)
        if removed:
            self._events = kept
            self.metrics.cleared += removed
        return removed

    # -- الحالة ------------------------------------------------------------------

    def fill_fraction(self) -> tuple[int, int]:
        """نسبة الامتلاء كسر مختزل حتمي."""
        import math
        common = math.gcd(len(self._events), self._capacity) or 1
        return (len(self._events) // common, self._capacity // common)

    def metrics_snapshot(self) -> dict[str, int]:
        """لقطة عدادات حتمية."""
        return {
            "accepted": self.metrics.accepted,
            "replaced": self.metrics.replaced,
            "cleared": self.metrics.cleared,
            "current": len(self._events),
        }


def render_buffer(buffer: RingBuffer, limit: int | None = None) -> str:
    """يرندر المخزن عربيًا بشكل حتمي."""
    if not isinstance(buffer, RingBuffer):
        raise RingBufferError("buffer_invalid", "المُرندَر يتطلب RingBuffer")
    events = buffer.snapshot(limit)
    numerator, denominator = buffer.fill_fraction()
    lines = [
        "المخزن الحلقي — حي: " + str(len(buffer))
        + " | امتلاء: " + str(numerator) + "/" + str(denominator)
        + " | مقبول: " + str(buffer.metrics.accepted)
        + " | مستبدل: " + str(buffer.metrics.replaced)
    ]
    for event in events:
        lines.append("- [" + str(event.at_ms) + "] " + event.message)
    return "\n".join(lines)


__all__ = [
    "RingBufferError",
    "RingEvent",
    "RingMetrics",
    "RingBuffer",
    "render_buffer",
]
