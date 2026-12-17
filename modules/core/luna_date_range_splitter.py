# -*- coding: utf-8 -*-
"""تقسيم مدى التواريخ (S-ADJ) — شرائح حتمية لمعالجة دفعية.

تقارير طويلة تُعالج على شرائح زمنية؛ هذا القاطع يقسم مدى تاريخين
إلى شرائح متساوية (أيام) مع آخر شريحة بالباقي، ويحصي التداخلات
بين مديين — بلا ساعة داخلية ولا I/O، والتحقق من الترتيب صارم.

العقد:
- التواريخ نصوص ISO (يُستخدم محلل الجلسات المشترك) — غير صالح ⇒ خطأ.
- البداية قبل النهاية (بدقة اليوم)؛ التساوي ⇒ شريحة واحدة صفرية مرفوضة.
- حجم الشريحة 1..365 يومًا؛ آخر شريحة قد تكون أقصر.
- المدى الأكبر من 10 سنوات ⇒ رفض (حماية من التقسيم العملاق).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta

from modules.core.veio_event_query import parse_ts

__all__ = ["RangeError", "DateSlice", "split_range", "overlap_days", "MAX_SPAN_DAYS"]

MAX_SPAN_DAYS = 3650


class RangeError(ValueError):
    """مدى تواريخ غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class DateSlice:
    """شريحة زمنية: بداية ونهاية (شاملة البداية، حصرية النهاية عدا الأخيرة)."""

    index: int
    start: str
    end: str
    days: int

    def to_dict(self) -> "dict":
        return {"index": self.index, "start": self.start, "end": self.end, "days": self.days}


def _to_date(text: str, label: str) -> date:
    stamp = parse_ts(text)
    if stamp is None:
        raise RangeError(f"تاريخ {label} غير صالح: {text!r}")
    return stamp.date()


def split_range(start_text: str, end_text: str, slice_days: int = 30) -> "list":
    """يقسم المدى لشرائح — الترتيب والحجم متحقق منهما."""
    start = _to_date(start_text, "البداية")
    end = _to_date(end_text, "النهاية")
    if end <= start:
        raise RangeError(f"النهاية يجب أن تلي البداية: {start} → {end}")
    span = (end - start).days
    if span > MAX_SPAN_DAYS:
        raise RangeError(f"المدى يتجاوز {MAX_SPAN_DAYS} يومًا: {span}")
    if not isinstance(slice_days, int) or isinstance(slice_days, bool) or not (1 <= slice_days <= 365):
        raise RangeError(f"حجم الشريحة بين 1 و365 يومًا: {slice_days!r}")
    slices: "list" = []
    cursor = start
    index = 0
    while cursor < end:
        slice_end = min(cursor + timedelta(days=slice_days), end)
        slices.append(DateSlice(
            index=index,
            start=cursor.isoformat(),
            end=slice_end.isoformat(),
            days=(slice_end - cursor).days,
        ))
        cursor = slice_end
        index += 1
    return slices


def overlap_days(first_start: str, first_end: str, second_start: str, second_end: str) -> int:
    """أيام التداخل بين مديين — صفر عند عدم التقاطع."""
    a_start = _to_date(first_start, "الأول-البداية")
    a_end = _to_date(first_end, "الأول-النهاية")
    b_start = _to_date(second_start, "الثاني-البداية")
    b_end = _to_date(second_end, "الثاني-النهاية")
    if a_end <= a_start or b_end <= b_start:
        raise RangeError("كل مدى يحتاج نهاية تلي بدايته")
    latest_start = max(a_start, b_start)
    earliest_end = min(a_end, b_end)
    if earliest_end <= latest_start:
        return 0
    return (earliest_end - latest_start).days
