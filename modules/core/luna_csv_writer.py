"""luna_csv_writer — كتابة CSV بذكاء: اقتباس تلقائي وفواصل مخصصة.

مخرجات سلاسل جاهزة مع دعم عربي كامل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import csv as _csv
import io as _io


def escape_field(value, delimiter=",", quote_char='"'):
    "يقتبس حقلًا عند الحاجة فقط."
    text = "" if value is None else str(value)
    needs = (delimiter in text or quote_char in text
             or "\n" in text or "\r" in text)
    if not needs:
        return text
    return quote_char + text.replace(quote_char, quote_char * 2) + quote_char


def build_row(values, delimiter=","):
    "يبني سطر CSV من قائمة قيم."
    if delimiter == '"':
        raise ValueError("delimiter cannot be a quote char")
    return delimiter.join(escape_field(v, delimiter) for v in values)


def build_table(rows, headers=None, delimiter=",", include_headers=True):
    "يبني جدول CSV كاملًا."
    lines = []
    if headers and include_headers:
        lines.append(build_row(headers, delimiter))
    for row in rows:
        lines.append(build_row(row, delimiter))
    return "\n".join(lines) + ("\n" if lines else "")


def from_dicts(records, columns=None, delimiter=","):
    "يكتب قائمة قواميس كجدول بأعمدة محددة أو مستنتجة."
    if not records:
        return ""
    if columns is None:
        seen = []
        for record in records:
            for key in record:
                if key not in seen:
                    seen.append(key)
        columns = seen
    lines = [build_row(columns, delimiter)]
    for record in records:
        lines.append(build_row([record.get(col, "") for col in columns], delimiter))
    return "\n".join(lines) + "\n"


def standard_write(rows, headers=None):
    "كتابة عبر وحدة csv القياسية (مرجع التوافق)."
    buffer = _io.StringIO()
    writer = _csv.writer(buffer)
    if headers:
        writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buffer.getvalue()


def quoted_count(line, delimiter=","):
    "عدد الحقول المقتبسة في سطر."
    line = str(line or "")
    reader = _csv.reader([line], delimiter=delimiter)
    row = next(reader, [])
    return sum(1 for field in row if delimiter in field or '"' in field or "\n" in field)


def field_count(line, delimiter=","):
    "عدد الحقول في سطر CSV."
    reader = _csv.reader([str(line or "")], delimiter=delimiter)
    return len(next(reader, []))


def validate_row(row, expected_columns):
    "يتحقق من طول صف."
    expected_columns = int(expected_columns)
    if len(row) != expected_columns:
        raise ValueError("row has " + str(len(row)) + " fields, expected " + str(expected_columns))
    return True


def to_tsv(rows, headers=None):
    "اختصار TSV."
    return build_table(rows, headers=headers, delimiter="\t")


def to_semicolon(rows, headers=None):
    "اختصار فاصل منقوطة."
    return build_table(rows, headers=headers, delimiter=";")


def stats(table_text, delimiter=","):
    "إحصاء جدول: أسطر، أعمدة، مقتبس."
    text = str(table_text or "")
    lines = [l for l in text.splitlines() if l]
    if not lines:
        return {"rows": 0, "columns": 0, "quoted_fields": 0}
    columns = field_count(lines[0], delimiter)
    quoted = sum(quoted_count(l, delimiter) for l in lines)
    return {"rows": len(lines), "columns": columns, "quoted_fields": quoted}


__all__ = [
    "escape_field", "build_row", "build_table", "from_dicts",
    "standard_write", "quoted_count", "field_count", "validate_row",
    "to_tsv", "to_semicolon", "stats",
]
