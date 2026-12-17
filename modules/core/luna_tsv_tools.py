"""luna_tsv_tools — أدوات TSV.

جداول مفصولة بجدولة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_tsv_line(line):
        "يقسم سطر TSV."
        return str(line).rstrip("\n\r").split("\t")


def tsv_to_rows(text):
        "نص TSV إلى صفوف، مع تجاهل الأسطر الفارغة."
        rows = []
        for line in str(text).splitlines():
                if line.strip():
                        rows.append(parse_tsv_line(line))
        return rows


def rows_to_tsv(rows):
        "صفوف إلى نص TSV."
        return "\n".join("\t".join(str(cell) for cell in row) for row in rows)


def column_extract(rows, index):
        "عمود محدد من الصفوف."
        return [row[index] for row in rows if index < len(row)]


def align_columns(rows, pad=" "):
        "يضبط عرض الأعمدة لمحاذاة نصية."
        if not rows:
                return []
        width = max(len(row) for row in rows)
        widths = [0] * width
        for row in rows:
                for i, cell in enumerate(row):
                        widths[i] = max(widths[i], len(str(cell)))
        out = []
        for row in rows:
                cells = []
                for i in range(width):
                        cell = str(row[i]) if i < len(row) else ""
                        cells.append(cell.ljust(widths[i], pad))
                out.append("  ".join(cells).rstrip())
        return out


def transpose_rows(rows):
        "تبديل الصفوف بالأعمدة."
        if not rows:
                return []
        width = max(len(row) for row in rows)
        return [[(row[i] if i < len(row) else "") for row in rows] for i in range(width)]


__all__ = [
        "parse_tsv_line", "tsv_to_rows", "rows_to_tsv",
        "column_extract", "align_columns", "transpose_rows",
]
