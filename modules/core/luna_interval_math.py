"""Time-interval arithmetic: merging, gaps, intersections (pure, exact).

Closed-open intervals [start, end) with exact arithmetic: دمج المتداخل
والمتلاصق، فجوات داخل نافذة، تقاطع فترتين، واحتواء — كلها حتمية بلا
ساعات ولا جداول. الحدود صارمة والفترات الفارغة تُرفض (لا [5,5)).

Design:
- Interval مجمّدة: بداية < نهاية إلزامًا (فترة فارغة = خطأ واضح)؛
- merge_intervals: دمج تراكمي حتمي (المتلاصق يتضمن الحافة المشتركة)؛
- gaps_within(freetime window): فجوات التغطية داخل نافذة مرسومة؛
- intersect: تقاطع فترتين أو فارغ؛ contains/overlaps مساعدات دقيقة؛
- total_duration: مجموع دقيق بلا ازدواج بعد الدمج؛
- render_timeline: عرض عربي حتمي.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_INTERVALS = 2_000
_MAX_BOUND = 4_102_444_800_000  # ~2100 ميلادي بالمللي


class IntervalError(ValueError):
    """خطأ حساب فترات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _valid_bound(value: object, code: str) -> int:
    if not isinstance(value, int) or isinstance(value, bool) or value < 0 or value > _MAX_BOUND:
        raise IntervalError(code, "الحد عدد مللي ضمن النطاق المسموح")
    return value


@dataclass(frozen=True)
class Interval:
    """فترة مغلقة-مفتوحة [بداية، نهاية) غير فارغة."""

    start: int
    end: int

    def __post_init__(self) -> None:
        _valid_bound(self.start, "bound_invalid")
        _valid_bound(self.end, "bound_invalid")
        if self.end <= self.start:
            raise IntervalError("empty_interval", "نهاية الفترة يجب أن تتجاوز بدايتها")

    @property
    def duration(self) -> int:
        return self.end - self.start

    def contains(self, moment: int) -> bool:
        """هل اللحظة داخل الفترة؟ (البداية شاملة والنهاية حصرية)."""
        if not isinstance(moment, int) or isinstance(moment, bool):
            raise IntervalError("moment_invalid", "اللحظة عدد صحيح")
        return self.start <= moment < self.end

    def overlaps(self, other: "Interval") -> bool:
        """هل تتقاطع فترتان؟ (الحافة المشتركة ليست تقاطعًا)."""
        if not isinstance(other, Interval):
            raise IntervalError("interval_invalid", "التقاطع يتطلب Interval")
        return self.start < other.end and other.start < self.end

    def contains_interval(self, other: "Interval") -> bool:
        """هل تضم الفترة أخرى بالكامل؟"""
        if not isinstance(other, Interval):
            raise IntervalError("interval_invalid", "الاحتواء يتطلب Interval")
        return self.start <= other.start and other.end <= self.end


def _validated_intervals(intervals: list[Interval]) -> list[Interval]:
    if not isinstance(intervals, list):
        raise IntervalError("intervals_invalid", "الفترات يجب أن تكون قائمة")
    if len(intervals) > _MAX_INTERVALS:
        raise IntervalError("too_many_intervals", "عدد الفترات يتجاوز السقف: " + str(_MAX_INTERVALS))
    for interval in intervals:
        if not isinstance(interval, Interval):
            raise IntervalError("interval_invalid", "كل عنصر يجب أن يكون Interval")
    return list(intervals)


def merge_intervals(intervals: list[Interval]) -> tuple[Interval, ...]:
    """يدمج المتداخل والمتلاصق حتميًا (بترتيب البداية)."""
    ordered = sorted(_validated_intervals(intervals), key=lambda item: (item.start, item.end))
    merged: list[Interval] = []
    for interval in ordered:
        if merged and interval.start <= merged[-1].end:
            last = merged[-1]
            if interval.end > last.end:
                merged[-1] = Interval(start=last.start, end=interval.end)
        else:
            merged.append(interval)
    return tuple(merged)


def total_duration(intervals: list[Interval]) -> int:
    """المجموع الحقيقي بعد إزالة الازدواج (لا عدّ مرتين للتقاطع)."""
    return sum(interval.duration for interval in merge_intervals(intervals))


def intersect(first: Interval, second: Interval) -> Interval | None:
    """تقاطع فترتين أو None إن لم يتقاطعا."""
    if not isinstance(first, Interval) or not isinstance(second, Interval):
        raise IntervalError("interval_invalid", "التقاطع يتطلب فترتين")
    start = max(first.start, second.start)
    end = min(first.end, second.end)
    if start >= end:
        return None
    return Interval(start=start, end=end)


def gaps_within(intervals: list[Interval], window: Interval) -> tuple[Interval, ...]:
    """فجوات التغطية داخل نافذة: ما لم تغطه الفترات فيها."""
    _validated_intervals(intervals)
    if not isinstance(window, Interval):
        raise IntervalError("window_invalid", "النافذة يجب أن تكون Interval")
    merged = [interval for interval in merge_intervals(intervals) if intersect(interval, window) is not None]
    gaps: list[Interval] = []
    cursor = window.start
    for interval in merged:
        start = max(interval.start, cursor)
        if start > cursor:
            gaps.append(Interval(start=cursor, end=start))
        cursor = max(cursor, min(interval.end, window.end))
        if cursor >= window.end:
            return tuple(gaps)
    if cursor < window.end:
        gaps.append(Interval(start=cursor, end=window.end))
    return tuple(gaps)


def render_timeline(intervals: list[Interval], label: str = "الفترات") -> str:
    """يرندر الفترات بعد الدمج عربيًا بشكل حتمي."""
    merged = merge_intervals(intervals)
    if not isinstance(label, str) or not label.strip():
        raise IntervalError("label_invalid", "التسمية نص غير فارغ")
    lines = [
        label + " — مدمجة: " + str(len(merged))
        + " | المجموع: " + str(total_duration(intervals))
    ]
    for interval in merged:
        lines.append("- [" + str(interval.start) + ", " + str(interval.end) + ")")
    return "\n".join(lines)


__all__ = [
    "IntervalError",
    "Interval",
    "merge_intervals",
    "total_duration",
    "intersect",
    "gaps_within",
    "render_timeline",
]
