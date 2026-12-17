"""luna_csv_read — قراءة CSV يدويًا بلا مكتبة csv.

اقتباسات وفواصل وفهارس أعمدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_line(line, delimiter=",", quote='"'):
    "يحلل سطر CSV واحد مع اقتباسات."
    line = str(line or "").rstrip("\n").rstrip("\r")
    fields = []
    current = []
    in_quotes = False
    index = 0
    while index < len(line):
        ch = line[index]
        if in_quotes:
            if ch == quote:
                if index + 1 < len(line) and line[index + 1] == quote:
                    current.append(quote)
                    index += 2
                    continue
                in_quotes = False
            else:
                current.append(ch)
        else:
            if ch == quote and not current:
                in_quotes = True
            elif ch == delimiter:
                fields.append("".join(current))
                current = []
            else:
                current.append(ch)
        index += 1
    fields.append("".join(current))
    return fields


def parse_text(text, delimiter=",", has_header=True):
    "يحلل نص CSV كاملًا: (header، rows)."
    rows = []
    for line in str(text or "").splitlines():
        if not line.strip():
            continue
        rows.append(parse_line(line, delimiter))
    if not rows:
        return None, []
    if has_header:
        return rows[0], rows[1:]
    return None, rows


def rows_as_dicts(text, delimiter=","):
    "كل صف قاموس بعناوين الأعمدة."
    header, rows = parse_text(text, delimiter, has_header=True)
    if header is None:
        return []
    out = []
    for row in rows:
        record = {}
        for i, col in enumerate(header):
            record[col] = row[i] if i < len(row) else ""
        out.append(record)
    return out


def column(text, name_or_index, delimiter=",", skip_missing=False):
    "عمود واحد بقيمه."
    header, rows = parse_text(text, delimiter, has_header=True)
    if header is not None and isinstance(name_or_index, str):
        if name_or_index not in header:
            if skip_missing:
                return []
            raise ValueError("no column: " + str(name_or_index))
        index = header.index(name_or_index)
    else:
        index = int(name_or_index)
    out = []
    for row in rows:
        if index < len(row) or not skip_missing:
            out.append(row[index] if index < len(row) else "")
    return out


def detect_delimiter(text):
    "يخمن الفاصل: ، أو ; أو tab أو ,."
    text = str(text or "")
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        raise ValueError("empty csv")
    sample = lines[0]
    scores = {",": sample.count(","), ";": sample.count(";"),
              "\t": sample.count("\t"), "،": sample.count("،")}
    best = max(scores, key=scores.get)
    if scores[best] == 0:
        raise ValueError("no delimiter found")
    return best


def to_rows_of_ints(text, delimiter=","):
    "يحول كل الخلايا لأعداد صحيحة عند الإمكان."
    _, rows = parse_text(text, delimiter, has_header=False)
    out = []
    for row in rows:
        converted = []
        for cell in row:
            try:
                converted.append(int(cell))
            except ValueError:
                converted.append(cell)
        out.append(converted)
    return out


def count_records(text, delimiter=","):
    "عدد سجلات البيانات بلا الترويسة."
    _, rows = parse_text(text, delimiter, has_header=True)
    return len(rows)


def summary_column(text, name, delimiter=","):
    "ملخص عمود رقمي: min/max/sum."
    values = column(text, name, delimiter)
    numbers = []
    for value in values:
        try:
            numbers.append(float(value))
        except ValueError:
            continue
    if not numbers:
        raise ValueError("no numeric values in column: " + str(name))
    return {"min": min(numbers), "max": max(numbers), "sum": sum(numbers),
            "count": len(numbers)}


__all__ = [
    "parse_line", "parse_text", "rows_as_dicts", "column",
    "detect_delimiter", "to_rows_of_ints", "count_records", "summary_column",
]
