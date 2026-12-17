"""luna_csv_reader — محلل CSV نقي: اقتباس، اقتباس مزدوج، فواصل مخصصة، أسطر متعددة.

لا يستخدم مكتبة csv القياسية؛ تنفيذ مستقل مع خمن فاصل وتصدير آمن.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_SNIFF_DELIMS = [",", ";", "\t", "|"]


def _end_of_line(text, i, n):
    """يرجع الموضع بعد نهاية السطر بدءًا من i مع معالجة CRLF."""
    if i < n and text[i] == "\r":
        i += 1
        if i < n and text[i] == "\n":
            i += 1
        return i
    if i < n and text[i] == "\n":
        return i + 1
    return i


def parse_field(text, pos, delim):
    """يوزع حقلًا بدءًا من pos؛ يرجع (القيمة، الموضع التالي، الحالة).

    الحالة واحدة من: field (فاصل)، eol (نهاية سطر)، eof (نهاية النص).
    """
    n = len(text)
    if pos < n and text[pos] == '"':
        out = []
        i = pos + 1
        while i < n:
            ch = text[i]
            if ch == '"':
                if i + 1 < n and text[i + 1] == '"':
                    out.append('"')
                    i += 2
                    continue
                i += 1
                if i < n and text[i] == delim:
                    return "".join(out), i + 1, "field"
                if i < n and text[i] in "\r\n":
                    return "".join(out), _end_of_line(text, i, n), "eol"
                if i >= n:
                    return "".join(out), n, "eof"
                out.append(text[i])
                i += 1
                continue
            out.append(ch)
            i += 1
        return "".join(out), n, "eof"
    out = []
    i = pos
    while i < n:
        ch = text[i]
        if ch == delim:
            return "".join(out), i + 1, "field"
        if ch in "\r\n":
            return "".join(out), _end_of_line(text, i, n), "eol"
        out.append(ch)
        i += 1
    return "".join(out), n, "eof"


def parse_rows(text, delim=","):
    """يوزع نص CSV إلى قائمة صفوف (قوائم نصوص) مع تجاهل الأسطر الفارغة."""
    rows = []
    i = 0
    n = len(text)
    row = []
    while i <= n:
        value, i, state = parse_field(text, i, delim)
        row.append(value)
        if state == "field":
            continue
        if not (len(row) == 1 and row[0] == ""):
            rows.append(row)
        row = []
        if state == "eof":
            break
    return rows


def parse_records(text, delim=None):
    """يوزع CSV إلى قوائم قواميس باستخدام الصف الأول كرؤوس."""
    if delim is None:
        delim = sniff_delim(text)
    rows = parse_rows(text, delim)
    if not rows:
        return []
    header = rows[0]
    records = []
    for row in rows[1:]:
        record = {}
        for idx, key in enumerate(header):
            record[key] = row[idx] if idx < len(row) else ""
        records.append(record)
    return records


def sniff_delim(text):
    """يخمّن الفاصل من أول سطر غير فارغ: الأكثر تكرارًا بين , ; tab |."""
    for line in (text or "").splitlines():
        if not line.strip():
            continue
        best, best_count = ",", -1
        for d in _SNIFF_DELIMS:
            count = line.count(d)
            if count > best_count:
                best, best_count = d, count
        return best if best_count > 0 else ","
    return ","


def column(records, key):
    """يستخرج عمودًا من قائمة قواميس كقائمة قيم."""
    return [record.get(key, "") for record in records]


def _needs_quotes(value, delim):
    if delim in value or '"' in value or "\n" in value or "\r" in value:
        return True
    return value != value.strip()


def rows_to_text(rows, delim=","):
    """يصدّر صفوفًا إلى نص CSV مع اقتباس الحقول الحرجة فقط."""
    lines = []
    for row in rows:
        cells = []
        for cell in row:
            value = str(cell)
            if _needs_quotes(value, delim):
                value = '"' + value.replace('"', '""') + '"'
            cells.append(value)
        lines.append(delim.join(cells))
    if not lines:
        return ""
    return "\n".join(lines) + "\n"


__all__ = [
    "parse_field", "parse_rows", "parse_records", "sniff_delim",
    "column", "rows_to_text",
]
