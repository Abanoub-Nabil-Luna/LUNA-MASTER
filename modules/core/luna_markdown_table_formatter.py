# -*- coding: utf-8 -*-
"""منسّق جداول ماركداون (S-ADJ) — عرض حتمي بعرض أعمدة محسوب.

التقارير تُعرض كجداول؛ هذا المنسّق يحسب عرض كل عمود (مع مراعاة
عرض المحارف العربية الواسع تقريبيًا)، ينسّق الصفوف بخطوط فاصلة،
ويقطع الخلايا الفائقة بلا كسر كلمات — بلا I/O وحتمي بالكامل.

العقد:
- الجدول: رأس + صفوف؛ كل صف بنفس عدد الأعمدة وإلا خطأ صريح.
- العرض: max(len خلية) + حشوة 1؛ الحد الأقصى لكل عمود قابل للضبط.
- المحاذاة: عربية/افتراضية يمين غير متاح في ماركداون — نستخدم يسار القاعدة مع حشوة.
- الخلية الفارغة تُعرض عمودية فاصلة فقط.
"""
from __future__ import annotations

from typing import Iterable, Sequence

__all__ = ["TableFormatError", "format_markdown_table", "display_width"]

_WIDE_RE = None  # يُبنى خاملًا


class TableFormatError(ValueError):
    """جدول غير قابل للتنسيق — رسائل عربية."""


def _wide_ranges() -> "list":
    return [(0x1100, 0x115F), (0x2E80, 0xA4CF), (0xAC00, 0xD7A3),
            (0xF900, 0xFAFF), (0xFE30, 0xFE6F), (0xFF00, 0xFF60),
            (0xFFE0, 0xFFE6)]


def display_width(text: str) -> int:
    """عرض تقديري: المحارف الواسعة عدّان، والباقي واحد."""
    width = 0
    for char in str(text):
        code = ord(char)
        if any(start <= code <= end for start, end in _wide_ranges()):
            width += 2
        else:
            width += 1
    return width


def _clip_cell(text: str, max_width: int) -> str:
    if display_width(text) <= max_width:
        return text
    out: list = []
    used = 0
    for char in text:
        char_width = display_width(char)
        if used + char_width > max_width - 1:
            break
        out.append(char)
        used += char_width
    return "".join(out) + "…"


def format_markdown_table(
    headers: Sequence,
    rows: Iterable,
    max_col_width: int = 30,
) -> str:
    """ينسّق جدولًا كاملًا — فشل مبكر عند تعارض الأعمدة."""
    if not isinstance(max_col_width, int) or isinstance(max_col_width, bool) or max_col_width < 5:
        raise TableFormatError(f"عرض العمود الأقصى ≥ 5: {max_col_width!r}")
    header_list = [str(h) for h in headers]
    if not header_list:
        raise TableFormatError("الرأس مطلوب")
    columns = len(header_list)
    normalized_rows: list = []
    for index, row in enumerate(rows):
        cells = [str(c) for c in row] if isinstance(row, (list, tuple)) else None
        if cells is None or len(cells) != columns:
            raise TableFormatError(f"صف {index} لا يطابق عدد الأعمدة {columns}")
        normalized_rows.append(cells)

    all_rows = [header_list] + normalized_rows
    widths = [0] * columns
    for row in all_rows:
        for col, cell in enumerate(row):
            clipped = _clip_cell(cell, max_col_width)
            widths[col] = max(widths[col], display_width(clipped))
    widths = [max(w, 3) for w in widths]

    def render(cells: "list") -> str:
        parts = ["|"]
        for col, cell in enumerate(cells):
            clipped = _clip_cell(cell, max_col_width)
            padding = widths[col] - display_width(clipped)
            parts.append(" " + clipped + " " * padding + " |")
        return "".join(parts)

    separator = "|" + "|".join(" " + "-" * w + " " for w in widths) + "|"
    lines = [render(header_list), separator]
    lines.extend(render(row) for row in normalized_rows)
    return "\n".join(lines)
