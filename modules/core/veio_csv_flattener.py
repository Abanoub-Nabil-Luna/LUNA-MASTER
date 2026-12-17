# -*- coding: utf-8 -*-
"""مفلطح CSV (S-ADJ) — تحليل نص CSV محدود بنفس قواعد المكتبة القياسية.

تقارير الجهاز تصل CSV؛ هذا المفلطح يحلل النص إلى صفوف مع دعم
الاقتباس والفواصل المخصصة، يتحقق من ثبات الأعمدة، ويحوّل الأرقام
بأمان (بلا eval) — حتمي وبلا I/O وبلا تفسير أكواد.

العقد:
- فاصل وحرف اقتباس حرف واحد لكل منهما — وإلا رفض مبكر.
- الاقتباس المزدوج داخل حقل مقتبس = محرف اقتباس حرفي.
- صفوف بأعمدة أقل/أكثر من الرأس تُرفض صراحة بعدم الثبات.
- التحويل: نص فارغ ⇒ None؛ عدد صحيح/عشري صالح ⇒ رقم؛ وإلا النص كما هو.
"""
from __future__ import annotations

from typing import Sequence

__all__ = ["CsvError", "parse_csv", "to_rows", "MAX_ROWS"]

MAX_ROWS = 10_000


class CsvError(ValueError):
    """CSV غير صالح — رسائل عربية صريحة."""


def _split_line(line: str, delimiter: str, quote: str) -> "list":
    """يقسم سطرًا واحدًا مع دعم الاقتباس — بلا اعتماديات."""
    fields: list = []
    current: list = []
    in_quotes = False
    index = 0
    length = len(line)
    while index < length:
        char = line[index]
        if in_quotes:
            if char == quote:
                if index + 1 < length and line[index + 1] == quote:
                    current.append(quote)
                    index += 1
                else:
                    in_quotes = False
            else:
                current.append(char)
        else:
            if char == quote and not current:
                in_quotes = True
            elif char == delimiter:
                fields.append("".join(current))
                current = []
            else:
                current.append(char)
        index += 1
    if in_quotes:
        raise CsvError("اقتباس غير مغلق في السطر")
    fields.append("".join(current))
    return fields


def _convert(field: str):
    if field == "":
        return None
    try:
        return int(field)
    except ValueError:
        pass
    try:
        value = float(field)
        if value != value:  # NaN نصيًا غير مقبول
            return field
        return value
    except ValueError:
        return field


def parse_csv(text: str, delimiter: str = ",", quote: str = '"') -> dict:
    """يحلل نص CSV كاملًا — رأس + صفوف محولة + عدّ مرفوض."""
    if not isinstance(text, str):
        raise CsvError("النص مطلوب")
    if len(delimiter) != 1 or delimiter in "\r\n":
        raise CsvError(f"الفاصل حرف واحد ليس سطرًا جديدًا: {delimiter!r}")
    if len(quote) != 1:
        raise CsvError(f"حرف الاقتباس واحد فقط: {quote!r}")
    if delimiter == quote:
        raise CsvError("الفاصل والاقتباس متطابقان")
    lines = [line for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    while lines and lines[-1] == "":
        lines.pop()
    if not lines:
        raise CsvError("نص CSV فارغ")
    if len(lines) > MAX_ROWS:
        raise CsvError(f"عدد الأسطر يتجاوز {MAX_ROWS}")

    header = _split_line(lines[0], delimiter, quote)
    rows: list = []
    for index, line in enumerate(lines[1:], start=2):
        fields = _split_line(line, delimiter, quote)
        if len(fields) != len(header):
            raise CsvError(f"سطر {index} بأعمدة {len(fields)} بدل {len(header)}")
        rows.append({header[col]: _convert(field) for col, field in enumerate(fields)})
    return {"header": header, "rows": rows, "count": len(rows)}


def to_rows(text: str, delimiter: str = ",", quote: str = '"') -> "list":
    """يعيد الصفوف كقوائم قيم — للفحص السريع."""
    return [list(row.values()) for row in parse_csv(text, delimiter, quote)["rows"]]


def column_values(text: str, column: str, delimiter: str = ",") -> Sequence:
    """قيم عمود واحد بالترتيب — عمود غائب ⇒ خطأ صريح."""
    parsed = parse_csv(text, delimiter)
    if column not in parsed["header"]:
        raise CsvError(f"عمود غير موجود: {column!r}")
    return [row[column] for row in parsed["rows"]]
