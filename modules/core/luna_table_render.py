"""Deterministic plain-text table renderer with width control (pure).

Renders small aligned tables for Arabic reports: عرض عمود يُحسب من أطول
خلية (ضمن سقف)، محاذاة يسار لكل الأعمدة افتراضيًا مع محاذاة يمين اختيارية
لأعمدة الأرقام، فواصل صريحة، ورؤوس إلزامية. بلا محارف رسم (box-drawing)
حتى يبقى النص صالحًا في كل بيئات العرض.

Design:
- render_table(headers, rows, aligns): عرض حتمي — نفس المدخل = نفس النص؛
- خلية أكثر من سقفها تُقطع بعلامة صريحة؛ عدد أعمدة الصف يجب أن يطابق
  الرؤوس؛ السطر الفاصل بشرطات بطول كل عمود؛
- _display_width: عرض تقريبي (يحسب العربية محرفًا واحدًا) موثق بحدوده؛
- أخطاء بأكواد واضحة.
"""
from __future__ import annotations

from dataclasses import dataclass

# حدود صارمة.
_MAX_COLUMNS = 8
_MAX_ROWS = 200
_MAX_CELL = 120
_MAX_WIDTH = 40
_TRUNCATION = "…"


class TableError(ValueError):
    """خطأ رندر الجداول: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class TableSpec:
    """مواصفة جدول: رؤوس ومحاذاة لكل عمود (L يسار، R يمين)."""

    headers: tuple[str, ...]
    aligns: tuple[str, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.headers, tuple) or not self.headers:
            raise TableError("headers_invalid", "الرؤوس مجموعة غير فارغة")
        if len(self.headers) > _MAX_COLUMNS:
            raise TableError("too_many_columns", "عدد الأعمدة يتجاوز السقف: " + str(_MAX_COLUMNS))
        for header in self.headers:
            if not isinstance(header, str) or not header.strip():
                raise TableError("header_invalid", "كل رأس نص غير فارغ")
        if not isinstance(self.aligns, tuple) or len(self.aligns) != len(self.headers):
            raise TableError("aligns_invalid", "المحاذاة مجموعة بطول الرؤوس")
        for align in self.aligns:
            if align not in ("L", "R"):
                raise TableError("align_invalid", "المحاذاة L أو R فقط")


def _display_width(text: str) -> int:
    """عرض تقريبي: عدد المحارف (العربية عرضها 1 هنا — حدود موثقة)."""
    return len(text)


def _clip(cell: str, width: int) -> str:
    if _display_width(cell) <= width:
        return cell
    return cell[: max(1, width - len(_TRUNCATION))] + _TRUNCATION


def _pad(cell: str, width: int, align: str) -> str:
    padding = " " * (width - _display_width(cell))
    return cell + padding if align == "L" else padding + cell


def render_table(spec: TableSpec, rows: list[tuple[str, ...]]) -> str:
    """يرندر الجدول حتميًا: رأس، فاصل، ثم صفوف بمحاذاة صحيحة."""
    if not isinstance(spec, TableSpec):
        raise TableError("spec_invalid", "المواصفة يجب أن تكون TableSpec")
    if not isinstance(rows, list):
        raise TableError("rows_invalid", "الصفوف قائمة")
    if len(rows) > _MAX_ROWS:
        raise TableError("too_many_rows", "عدد الصفوف يتجاوز السقف: " + str(_MAX_ROWS))
    for row in rows:
        if not isinstance(row, tuple) or len(row) != len(spec.headers):
            raise TableError("row_width_mismatch", "عرض الصف يجب أن يطابق الرؤوس")
        for cell in row:
            if not isinstance(cell, str):
                raise TableError("cell_invalid", "كل خلية نص")
            if _display_width(cell) > _MAX_CELL:
                raise TableError("cell_too_long", "خلية أطول من السقف: " + str(_MAX_CELL))
    widths = []
    for index, header in enumerate(spec.headers):
        width = _display_width(header)
        for row in rows:
            width = max(width, _display_width(row[index]))
        widths.append(min(width, _MAX_WIDTH))
    header_line = " | ".join(
        _pad(_clip(header, widths[index]), widths[index], spec.aligns[index])
        for index, header in enumerate(spec.headers)
    )
    separator = "-+-".join("-" * width for width in widths)
    lines = [header_line, separator]
    for row in rows:
        lines.append(" | ".join(
            _pad(_clip(cell, widths[index]), widths[index], spec.aligns[index])
            for index, cell in enumerate(row)
        ))
    return "\n".join(lines)


def render_counts_table(label_header: str, count_header: str, pairs: list[tuple[str, int]]) -> str:
    """جدول أعداد جاهز: تسمية (يسار) + عدد (يمين) بترتيب الإدخال."""
    if not isinstance(label_header, str) or not label_header.strip():
        raise TableError("header_invalid", "رأس التسمية نص غير فارغ")
    if not isinstance(count_header, str) or not count_header.strip():
        raise TableError("header_invalid", "رأس العدد نص غير فارغ")
    spec = TableSpec(headers=(label_header, count_header), aligns=("L", "R"))
    rows: list[tuple[str, ...]] = []
    for label, count in pairs:
        if not isinstance(label, str) or not label.strip():
            raise TableError("label_invalid", "التسمية نص غير فارغ")
        if not isinstance(count, int) or isinstance(count, bool) or count < 0:
            raise TableError("count_invalid", "العدد عدد صحيح غير سالب")
        rows.append((label, str(count)))
    return render_table(spec, rows)


__all__ = [
    "TableError",
    "TableSpec",
    "render_table",
    "render_counts_table",
]
