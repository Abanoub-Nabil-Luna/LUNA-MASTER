"""luna_text_table — رسم جداول نصية بسيطة.

حدود ASCII ومحاذاة أعمدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _display_width(cell):
    "عرض النص تقريبيًا (كل حرف وحدة)."
    return len(str(cell))


def _pad(text, width, align="left"):
    "يحشو النص إلى عرض محدد."
    text = str(text)
    gap = width - _display_width(text)
    if gap <= 0:
        return text
    if align == "right":
        return " " * gap + text
    if align == "center":
        left = gap // 2
        return " " * left + text + " " * (gap - left)
    return text + " " * gap


def render(rows, headers=None, aligns=None):
    "يرسم جدولًا بإطار بسيط."
    if not rows and not headers:
        raise ValueError("empty table")
    table = []
    if headers:
        table.append([str(h) for h in headers])
    for row in rows:
        table.append([str(c) for c in row])
    columns = len(table[0])
    for row in table:
        if len(row) != columns:
            raise ValueError("ragged row: " + str(row))
    widths = [max(_display_width(row[i]) for row in table) for i in range(columns)]
    align_list = list(aligns or []) + ["left"] * columns
    border = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    out = [border]
    for index, row in enumerate(table):
        cells = []
        for i, cell in enumerate(row):
            cells.append(" " + _pad(cell, widths[i], align_list[i]) + " ")
        out.append("|" + "|".join(cells) + "|")
        if headers and index == 0:
            out.append(border)
    out.append(border)
    return "\n".join(out)


def render_simple(rows, headers=None):
    "جدول بمسافات فقط بلا حدود."
    if not rows:
        return ""
    table = list(rows)
    if headers:
        table = [list(headers)] + table
    columns = len(table[0])
    widths = [max(_display_width(row[i]) for row in table) for i in range(columns)]
    lines = []
    for index, row in enumerate(table):
        lines.append("  ".join(_pad(row[i], widths[i]) for i in range(columns)))
        if headers and index == 0:
            lines.append("-" * (sum(widths) + 2 * (columns - 1)))
    return "\n".join(lines)


def column_widths(rows, headers=None):
    "أعرض قيمة في كل عمود."
    table = list(rows)
    if headers:
        table = [list(headers)] + table
    if not table:
        return []
    columns = len(table[0])
    return [max(_display_width(row[i]) for row in table) for i in range(columns)]


def to_markdown(rows, headers=None):
    "جدول بصيغة ماركداون."
    if not rows and not headers:
        raise ValueError("empty table")
    table = list(rows)
    if headers:
        table = [list(headers)] + table
    columns = len(table[0])
    widths = [max(_display_width(row[i]) for row in table) for i in range(columns)]
    lines = []
    for index, row in enumerate(table):
        cells = [_pad(str(row[i]), widths[i]) for i in range(columns)]
        lines.append("| " + " | ".join(cells) + " |")
        if headers and index == 0:
            lines.append("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    return "\n".join(lines)


def parse_markdown_table(text):
    "يقرأ جدول ماركداون بسيطًا: (headers, rows)."
    lines = [l for l in str(text or "").strip().splitlines() if l.strip()]
    if len(lines) < 2:
        raise ValueError("not a markdown table")
    def split_row(line):
        parts = line.strip().strip("|").split("|")
        return [p.strip() for p in parts]
    headers = split_row(lines[0])
    columns = len(headers)
    rows = []
    for line in lines[2:]:
        cells = split_row(line)
        if len(cells) != columns:
            raise ValueError("ragged row: " + line)
        rows.append(cells)
    return headers, rows


def transpose(rows):
    "يقلب صفوفًا وأعمدة."
    if not rows:
        return []
    width = max(len(r) for r in rows)
    out = []
    for col in range(width):
        out.append([row[col] if col < len(row) else "" for row in rows])
    return out


__all__ = [
    "render", "render_simple", "column_widths", "to_markdown",
    "parse_markdown_table", "transpose",
]
