"""Recurring schedule grid: slot arithmetic with hard bounds (pure, deterministic).

A grid repeats every interval_ms inside a bounded window [start_ms, end_ms].
Answers, exactly and deterministically: هل لحظة معينة داخل فتحة نشطة؟ ما
الفتحات بين لحظتين؟ ما نسبة التغطية؟ هل يتقاطع شبكان؟ لا ساعة نظام ولا
جدولة خيوط — حساب فترات صرف بحدود صارمة تمنع التعداد الهائل.

Design:
- GridSpec مجمّدة: فاصل، نافذة، مدة فتحة (لا تتجاوز الفاصل)؛
- is_active(at_ms): اللحظة داخل فتحة نشطة (بداية شاملة، نهاية حصرية)؛
- slots_between(from_ms, to_ms): تعداد مقيّد بسقف فتحات — التجاوز يرفع
  خطأ بدل قائمة هائلة؛
- coverage_fraction: حتمية بنسبة من عدد صحيحين مختزلين؛
- overlaps: تقاطع شبكين على المحور الزمني بمنطق فترات صريح؛
- render_grid: تقرير عربي حتمي.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

# حدود صارمة.
_MAX_INTERVAL_MS = 30 * 86_400_000      # شهر كامل أقصى فاصل
_MAX_WINDOW_SPAN_MS = 366 * 86_400_000  # سنة كاملة أقصى نافذة
_MAX_SLOTS = 10_000                     # سقف تعداد الفتحات في نداء واحد


class ScheduleGridError(ValueError):
    """خطأ استخدام شبكة الجدولة: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class GridSpec:
    """شبكة دورية: فاصل، نافذة زمنية، ومدة فتحة نشطة داخل كل دورة."""

    interval_ms: int
    start_ms: int
    end_ms: int
    slot_duration_ms: int

    def __post_init__(self) -> None:
        ints = (
            ("interval_ms", self.interval_ms),
            ("start_ms", self.start_ms),
            ("end_ms", self.end_ms),
            ("slot_duration_ms", self.slot_duration_ms),
        )
        for name, value in ints:
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ScheduleGridError(name + "_invalid", name + " يجب أن يكون عدد مللي غير سالب")
        if self.interval_ms == 0 or self.interval_ms > _MAX_INTERVAL_MS:
            raise ScheduleGridError("interval_invalid", "الفاصل يجب أن يكون بين 1 و " + str(_MAX_INTERVAL_MS))
        if self.end_ms <= self.start_ms:
            raise ScheduleGridError("window_invalid", "نهاية النافذة يجب أن تتجاوز بدايتها")
        if self.end_ms - self.start_ms > _MAX_WINDOW_SPAN_MS:
            raise ScheduleGridError("window_too_long", "النافذة أطول من السقف الزمني")
        if self.slot_duration_ms == 0 or self.slot_duration_ms > self.interval_ms:
            raise ScheduleGridError("slot_invalid", "مدة الفتحة يجب أن تكون بين 1 و طول الفاصل")

    @property
    def window_span_ms(self) -> int:
        return self.end_ms - self.start_ms

    def first_slot_start(self) -> int:
        """بداية أول فتحة (هي نفسها بداية النافذة)."""
        return self.start_ms

    def slot_count(self) -> int:
        """عدد الفتحات الكلي داخل النافذة (حتمي)."""
        span = self.window_span_ms
        full = span // self.interval_ms
        remainder = span - full * self.interval_ms
        return full + (1 if remainder >= self.slot_duration_ms else 0)

    def is_active(self, at_ms: int) -> bool:
        """هل اللحظة داخل فتحة نشطة؟ البداية شاملة والنهاية حصرية."""
        if not isinstance(at_ms, int) or isinstance(at_ms, bool) or at_ms < 0:
            raise ScheduleGridError("time_invalid", "اللحظة يجب أن تكون عدد مللي غير سالب")
        if at_ms < self.start_ms or at_ms >= self.end_ms:
            return False
        offset = at_ms - self.start_ms
        return (offset % self.interval_ms) < self.slot_duration_ms

    def slots_between(self, from_ms: int, to_ms: int) -> tuple[tuple[int, int], ...]:
        """فتحات [بداية، نهاية) المتقاطعة مع [من، إلى) بترتيب حتمي وسقف."""
        for name, value in (("from_ms", from_ms), ("to_ms", to_ms)):
            if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                raise ScheduleGridError(name + "_invalid", name + " يجب أن يكون عدد مللي غير سالب")
        if to_ms <= from_ms:
            return ()
        # أول فتحة تبدأ عند أو بعد from_ms (محاذاة للشبكة).
        offset = from_ms - self.start_ms
        if offset <= 0:
            first_index = 0
        else:
            first_index = math.ceil(offset / self.interval_ms)
        slots: list[tuple[int, int]] = []
        while True:
            slot_start = self.start_ms + first_index * self.interval_ms
            if slot_start >= min(to_ms, self.end_ms):
                break
            slot_end = min(slot_start + self.slot_duration_ms, self.end_ms)
            if slot_end > from_ms:
                slots.append((slot_start, slot_end))
                if len(slots) > _MAX_SLOTS:
                    raise ScheduleGridError("too_many_slots", "تعداد الفتحات تجاوز السقف: " + str(_MAX_SLOTS))
            first_index += 1
        return tuple(slots)

    def coverage_fraction(self) -> tuple[int, int]:
        """نسبة تغطية النافذة ك كسر مختزل (بسط/مقام) حتمي."""
        total = self.slot_count() * self.slot_duration_ms
        denominator = self.window_span_ms
        if denominator == 0:
            return (0, 1)
        common = math.gcd(total, denominator)
        return (total // common, denominator // common)


def overlaps(first: GridSpec, second: GridSpec) -> bool:
    """هل تتقاطع نوافذ الشبكتين زمنيًا؟ (منطق فترات صريح)."""
    if not isinstance(first, GridSpec) or not isinstance(second, GridSpec):
        raise ScheduleGridError("grid_invalid", "التقاطع يتطلب شبكتين GridSpec")
    return first.start_ms < second.end_ms and second.start_ms < first.end_ms


def render_grid(grid: GridSpec) -> str:
    """يرندر الشبكة عربيًا بشكل حتمي مع نسبة التغطية."""
    if not isinstance(grid, GridSpec):
        raise ScheduleGridError("grid_invalid", "المُرندَر يجب أن يكون GridSpec")
    numerator, denominator = grid.coverage_fraction()
    return (
        "شبكة الجدولة — فاصل: " + str(grid.interval_ms)
        + " | فتحات: " + str(grid.slot_count())
        + " | التغطية: " + str(numerator) + "/" + str(denominator)
    )


__all__ = [
    "ScheduleGridError",
    "GridSpec",
    "overlaps",
    "render_grid",
]
