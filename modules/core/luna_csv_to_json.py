"""luna_csv_to_json — تحويل CSV.

صفوف نصية إلى سجلات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_line(line, delimiter=","):
        "يقسم سطرًا مع دعم الاقتباس."
        line = str(line).rstrip("\n\r")
        fields = []
        current = []
        in_quotes = False
        i = 0
        while i < len(line):
                ch = line[i]
                if ch == '"':
                        if in_quotes and i + 1 < len(line) and line[i + 1] == '"':
                                current.append('"')
                                i += 1
                        else:
                                in_quotes = not in_quotes
                elif ch == delimiter and not in_quotes:
                        fields.append("".join(current))
                        current = []
                else:
                        current.append(ch)
                i += 1
        fields.append("".join(current))
        return fields


def rows_to_records(rows):
        "يحوّل صفوف [ترويسة, ...بيانات] لسجلات."
        if not rows:
                return []
        header = rows[0]
        records = []
        for row in rows[1:]:
                record = {}
                for i, key in enumerate(header):
                        record[key] = row[i] if i < len(row) else ""
                records.append(record)
        return records


def csv_text_to_records(text, delimiter=","):
        "من نص CSV كامل إلى سجلات."
        lines = [line for line in str(text).splitlines() if line.strip()]
        rows = [parse_line(line, delimiter) for line in lines]
        return rows_to_records(rows)


def guess_delimiter(line):
        "يخمن الفاصل الأكثر شيوعًا."
        candidates = [",", ";", "\t", "|"]
        counts = {c: line.count(c) for c in candidates}
        best = max(counts, key=lambda c: counts[c])
        return best if counts[best] > 0 else ","


def records_to_csv_text(records, delimiter=","):
        "يعيد بناء نص CSV من سجلات."
        if not records:
                return ""
        header = []
        for record in records:
                for key in record:
                        if key not in header:
                                header.append(key)
        lines = [delimiter.join(header)]
        for record in records:
                values = []
                for key in header:
                        value = str(record.get(key, ""))
                        if delimiter in value or '"' in value:
                                value = '"' + value.replace('"', '""') + '"'
                        values.append(value)
                lines.append(delimiter.join(values))
        return "\n".join(lines)


__all__ = [
        "parse_line", "rows_to_records", "csv_text_to_records",
        "guess_delimiter", "records_to_csv_text",
]
