# -*- coding: utf-8 -*-
"""نطاقات تظليل البحث (S-ADJ) — مواضع مطابقة حتمية.

تظليل نتائج البحث يحتاج نطاقات صحيحة؛ هذه الوحدة تحسب
نطاقات مطابقة نص (حساسة/غير حساسة للحالة)، بلا تداخل،
بترتيب الظهور، مع حد أقصى — حتمية بلا I/O.

العقد:
- الإبرة: نص غير فارغ ≤100؛ النص: غير فارغ.
- المسح: غير متداخل (الأول يفوز) — بترتيب الظهور.
- الحالة غير الحساسة: بالمقارنة الصغيرة (Arabic lower بلا مفاجآت).
- الحد: 200 نطاق — الزائد يُسقط بعدّه؛ الإبرة الأطول من النص ⇒ لا نطاقات.
"""
from __future__ import annotations

__all__ = ["SearchHighlightRanges", "HighlightError", "MAX_MATCHES", "MAX_NEEDLE"]


MAX_MATCHES = 200
MAX_NEEDLE = 100


class HighlightError(ValueError):
    """إبرة بحث تالفة — رسائل عربية."""


class SearchHighlightRanges:
    """حاسب نطاقات تظليل — حتمي."""

    def __init__(self, max_matches: object = MAX_MATCHES) -> None:
        if not isinstance(max_matches, int) or isinstance(max_matches, bool) \
                or not (1 <= max_matches <= 1000):
            raise HighlightError(f"حد المطابقات بين 1 و1000: {max_matches!r}")
        self._max = max_matches

    def find(self, text: object, needle: object,
             case_sensitive: object = True) -> "dict":
        """يجد نطاقات [start, end) غير متداخلة بترتيب الظهور."""
        if not isinstance(text, str) or not text:
            raise HighlightError("النص نص غير فارغ")
        if not isinstance(needle, str) or not needle.strip():
            raise HighlightError(f"الإبرة نص غير فارغ: {needle!r}")
        if len(needle) > MAX_NEEDLE:
            raise HighlightError(f"الإبرة أطول من {MAX_NEEDLE}")
        if not isinstance(case_sensitive, bool):
            raise HighlightError(f"case_sensitive منطقي: {case_sensitive!r}")
        haystack = text if case_sensitive else text.lower()
        target = needle if case_sensitive else needle.lower()
        ranges = []
        dropped = 0
        start = 0
        while start <= len(haystack) - len(target):
            index = haystack.find(target, start)
            if index == -1:
                break
            if len(ranges) >= self._max:
                dropped += 1
            else:
                ranges.append({"start": index, "end": index + len(target)})
            start = index + len(target)
        return {"ranges": ranges, "dropped": dropped,
                "total": len(ranges) + dropped,
                "case_sensitive": case_sensitive}
