# -*- coding: utf-8 -*-
"""موزع أعمدة الجدول (S-ADJ) — أوزان وحدود أدنى حتمية.

عرض الجدول ثابت والأعمدة تتفاوت؛ هذا الموزع يوزع العرض
الكل بنسب أوزان مع حد أدنى لكل عمود، والبقايا لأكبر
الكسور أولًا — حتمي بلا ساعة ولا I/O.

العقد:
- العمود: {min_width ≥0، weight ≥1}؛ العرض الكلي موجب.
- القواعد: مجموع الحدود الدنيا ≤ الكلي وإلا خطأ صريح؛
  التوزيع: أرضية متناسبة بعد خصم الحدود الدنيا + بقايا
  أكبر-بقية أولًا (تعادل بالفهرس).
- الناتج: عروض صحيحة بمجموع يساوي الكلي بالضبط.
"""
from __future__ import annotations

__all__ = ["TableColumnSizer", "SizerError", "MAX_COLUMNS"]


MAX_COLUMNS = 16


class SizerError(ValueError):
    """توزيع أعمدة تالف — رسائل عربية."""


class TableColumnSizer:
    """موزع عرض أعمدة — حتمي."""

    def __init__(self, columns: object) -> None:
        if not isinstance(columns, (list, tuple)) or not columns:
            raise SizerError("قائمة أعمدة فارغة")
        if len(columns) > MAX_COLUMNS:
            raise SizerError(f"حد أقصى {MAX_COLUMNS} أعمدة")
        parsed: "list" = []
        for item in columns:
            if isinstance(item, dict):
                min_width = item.get("min_width", 0)
                weight = item.get("weight", 1)
            elif isinstance(item, (tuple, list)) and len(item) in (1, 2):
                min_width = item[0]
                weight = item[1] if len(item) == 2 else 1
            else:
                raise SizerError(f"عمود غير مفهوم: {item!r}")
            if not isinstance(min_width, int) or isinstance(min_width, bool) or min_width < 0:
                raise SizerError(f"الحد الأدنى عدد غير سالب: {min_width!r}")
            if not isinstance(weight, int) or isinstance(weight, bool) or weight < 1:
                raise SizerError(f"الوزن عدد ≥1: {weight!r}")
            parsed.append({"min": min_width, "weight": weight})
        self._columns = parsed

    def distribute(self, total_width: object) -> "list":
        """يوزع عرضًا كليًا — عروض صحيحة مجموعها الكلي بالضبط."""
        if not isinstance(total_width, int) or isinstance(total_width, bool) or total_width <= 0:
            raise SizerError(f"العرض الكلي موجب: {total_width!r}")
        mins_total = sum(col["min"] for col in self._columns)
        if mins_total > total_width:
            raise SizerError(
                f"الحدود الدنيا ({mins_total}) تتجاوز العرض الكلي ({total_width})")
        remaining = total_width - mins_total
        weights = [col["weight"] for col in self._columns]
        weight_sum = sum(weights)
        raw = [remaining * w / weight_sum for w in weights]
        widths = [col["min"] + int(value) for col, value in zip(self._columns, raw)]
        remainder = total_width - sum(widths)
        order = sorted(range(len(raw)),
                       key=lambda i: (-(raw[i] - int(raw[i])), i))
        for i in order[:remainder]:
            widths[i] += 1
        return widths
