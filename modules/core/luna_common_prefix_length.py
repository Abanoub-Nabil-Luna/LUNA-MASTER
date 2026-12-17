# -*- coding: utf-8 -*-
"""وحدة LUNA — طول البادئة المشتركة (luna_common_prefix_length).

يقيس طول البادئة المشتركة بين نصين بحرف، مع سقف اختياري للمقارنة —
نصوص خالصة بلا خوارزميات ثقيلة.

العقد:
- المقارنة حرفًا بحرف من البداية حتى أول اختلاف أو نهاية أقصر
  نص.
- السقف الاختياري يحد أقصى عدد المحارف المقارنة؛ ويجب أن يكون
  عددًا صحيحًا موجبًا.
- النصان المتطابقان يعطيان طولهما المشترك؛ والنصان المختلفان
  من أول حرف يعطيان صفرًا.
- النصوص غير النصية مرفوضة برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["CommonPrefixError", "common_prefix_length"]


class CommonPrefixError(ValueError):
    """خطأ قياس البادئة — الرسائل عربية للمستخدم."""


def _require_text(value, position: str) -> None:
    """يفرض نصًا."""
    if not isinstance(value, str):
        raise CommonPrefixError(position + " يجب أن يكون نصًا، ووصل: " + type(value).__name__)


def common_prefix_length(first: str, second: str, cap: int = None) -> int:
    """يعيد طول البادئة المشتركة بين نصين.

    أمثلة:
    - ("استقبال", "استعلام") تعطي 3 ("است")، و("أ", "ب") تعطي 0.

    العقد: حتمية كاملة؛ والسقف يحد المقارنة دون التأثير على
    النتائج الأقصر منه.
    """
    _require_text(first, "النص الأول")
    _require_text(second, "النص الثاني")
    limit = None
    if cap is not None:
        if isinstance(cap, bool) or not isinstance(cap, int):
            raise CommonPrefixError("السقف يجب أن يكون عددًا صحيحًا")
        if cap <= 0:
            raise CommonPrefixError("السقف يجب أن يكون موجبًا")
        limit = cap
    count = 0
    max_compare = min(len(first), len(second))
    if limit is not None:
        max_compare = min(max_compare, limit)
    while count < max_compare:
        if first[count] != second[count]:
            break
        count += 1
    return count
