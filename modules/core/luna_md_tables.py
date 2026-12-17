"""luna_md_tables — تحليل جداول Markdown إلى صفوف ورؤوس.

يدعم الفواصل مع/بدون حواف، المحاذاة (:---:، ---:، :---)، والإخراج.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_ROW_SPLIT = _re.compile(r"\s*\|\s*")
_ALIGN_SEP = _re.compile(r"^\s*:?-{2,}:?\s*$")


def _split_row(line):
    "يقسم سطر جدول إلى خلايا مع مراعاة الحواف."
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    return [cell.strip() for cell in _ROW_SPLIT.split(body)]


def _is_separator(line):
    "هل السطر فاصل رؤوس مثل |---|:---:|?"
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|"):
        body = body[:-1]
    cells = _ROW_SPLIT.split(body)
    return bool(cells) and all(_ALIGN_SEP.match(cell) for cell in cells if cell != "") and any(cell for cell in cells)


def _alignment_of(cell):
    "يستخرج محاذاة خلية فاصل: left/right/center/none."
    text = cell.strip()
    left = text.startswith(":")
    right = text.endswith(":")
    if left and right:
        return "center"
    if right:
        return "right"
    if left:
        return "left"
    return "none"


def parse_table(lines):
    "يحلل أسطر جدول واحد إلى dict: header, rows, align."
    rows = []
    aligns = []
    for line in lines:
        if not line.strip():
            continue
        if _is_separator(line):
            aligns = [_alignment_of(cell) for cell in _split_row(line)]
            continue
        rows.append(_split_row(line))
    if not rows:
        return {"header": [], "rows": [], "align": []}
    header = rows[0]
    width = len(header)
    body = []
    for row in rows[1:]:
        padded = list(row[:width]) + [""] * (width - len(row))
        body.append(padded)
    if not aligns or len(aligns) != width:
        aligns = (aligns + ["none"] * width)[:width]
    return {"header": header, "rows": body, "align": aligns}


def find_tables(text):
    "يجد كل الجداول في نص Markdown؛ يرجع قائمة نتائج parse_table."
    data = str(text or "").splitlines()
    tables = []
    current = []
    for line in data + [""]:
        stripped = line.strip()
        if stripped and "|" in stripped:
            current.append(line)
        else:
            if len(current) >= 2:
                tables.append(parse_table(current))
            current = []
    return tables


def to_records(table):
    "يحوّل جدولًا إلى قائمة قواميس بالرؤوس."
    header = table["header"]
    records = []
    for row in table["rows"]:
        record = {}
        for idx, key in enumerate(header):
            record[key] = row[idx] if idx < len(row) else ""
        records.append(record)
    return records


def render_table(table):
    "يرندر جدولًا إلى نص Markdown قياسي."
    header = table["header"]
    if not header:
        return ""
    aligns = table.get("align") or ["none"] * len(header)
    def sep_for(a):
        if a == "center":
            return ":---:"
        if a == "right":
            return "---:"
        if a == "left":
            return ":---"
        return "---"
    lines = ["| " + " | ".join(header) + " |"]
    lines.append("| " + " | ".join(sep_for(a) for a in aligns) + " |")
    for row in table["rows"]:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines) + "\n"


def column(table, name):
    "يرجع عمودًا بالاسم كقائمة قيم."
    header = table["header"]
    if name not in header:
        return []
    idx = header.index(name)
    return [row[idx] for row in table["rows"]]


def sort_rows(table, name, reverse=False):
    "يرجع جدولًا مرتبًا حسب عمود (ترتيب نصي مستقر)."
    header = table["header"]
    if name not in header:
        return table
    idx = header.index(name)
    clone = {"header": list(header), "rows": sorted(table["rows"], key=lambda r: r[idx], reverse=reverse), "align": list(table["align"])}
    return clone


__all__ = ["parse_table", "find_tables", "to_records", "render_table", "column", "sort_rows"]
