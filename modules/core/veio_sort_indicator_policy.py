# -*- coding: utf-8 -*-
"""سياسة مؤشر الترتيب (S-ADJ) — دورة نقر أعمدة حتمية.

نقر رؤوس الأعمدة يغير الترتيب؛ هذه السياسة تدير دورة
(صاعد ⇐ هابط ⇐ بلا) لكل عمود، وعمودًا نشطًا وحيدًا افتراضيًا
(النقر لعمود آخر يصفّر السابق) — حتمية بلا I/O.

العقد:
- الدورة: none→asc→desc→none (نقرات متتالية مررة بالعدّ).
- العمود الواحد: النقر لعمود جديد يعيد السابق none.
- الوضع المتعدد: قائمة أعمدة بأولوية (الأحدث أولًا) — حد 3.
- الحالة غير معروفة ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["SortIndicatorPolicy", "SortError", "DIRECTIONS", "MAX_MULTI_SORT"]


DIRECTIONS = ("none", "asc", "desc")
MAX_MULTI_SORT = 3
NEXT_DIRECTION = {"none": "asc", "asc": "desc", "desc": "none"}


class SortError(ValueError):
    """حالة ترتيب تالف — رسائل عربية."""


class SortIndicatorPolicy:
    """سياسة مؤشر ترتيب أعمدة — حتمية."""

    def __init__(self, multi_sort: object = False, max_multi: object = MAX_MULTI_SORT) -> None:
        if not isinstance(multi_sort, bool):
            raise SortError(f"multi_sort منطقي: {multi_sort!r}")
        if not isinstance(max_multi, int) or isinstance(max_multi, bool) \
                or not (1 <= max_multi <= MAX_MULTI_SORT):
            raise SortError(f"حد التعدد بين 1 و{MAX_MULTI_SORT}: {max_multi!r}")
        self._multi = multi_sort
        self._max_multi = max_multi
        self._states: "dict" = {}
        self._order: "list" = []

    def _clean_column(self, column: object) -> str:
        if not isinstance(column, str) or not column.strip():
            raise SortError(f"اسم العمود مطلوب: {column!r}")
        return column.strip()

    def click(self, column: object) -> "dict":
        """يعالج نقرة رأس عمود — يحدّث الدورة والأولوية."""
        clean = self._clean_column(column)
        current = self._states.get(clean, "none")
        new_direction = NEXT_DIRECTION[current]
        self._states[clean] = new_direction
        if new_direction == "none":
            self._order = [col for col in self._order if col != clean]
        else:
            if not self._multi:
                for col in self._order:
                    if col != clean:
                        self._states[col] = "none"
                self._order = [clean]
            else:
                self._order = [col for col in self._order if col != clean]
                self._order.insert(0, clean)
                while len(self._order) > self._max_multi:
                    oldest = self._order.pop()
                    self._states[oldest] = "none"
        return {"column": clean, "direction": new_direction,
                "active": list(reversed(self._order))}

    def indicator(self, column: object) -> "str":
        """رمز المؤشر: ↑ صاعد، ↓ هابط، فراغ بلا ترتيب."""
        clean = self._clean_column(column)
        direction = self._states.get(clean, "none")
        if direction == "asc":
            return "↑"
        if direction == "desc":
            return "↓"
        return ""

    def states(self) -> "dict":
        return dict(sorted(self._states.items()))
