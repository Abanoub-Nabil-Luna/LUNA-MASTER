"""luna_csv_line_parse — تحليل سطر CSV.

فواصل وعلامات اقتباس أساسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_line(line, delimiter=","):
        "يحلل سطر CSV مع دعم الاقتباس."
        line = str(line)
        fields = []
        current = []
        in_quotes = False
        index = 0
        while index < len(line):
                char = line[index]
                if in_quotes:
                        if char == '"':
                                if index + 1 < len(line) and line[index + 1] == '"':
                                        current.append('"')
                                        index += 1
                                else:
                                        in_quotes = False
                        else:
                                current.append(char)
                else:
                        if char == '"':
                                in_quotes = True
                        elif char == delimiter:
                                fields.append("".join(current))
                                current = []
                        else:
                                current.append(char)
                index += 1
        fields.append("".join(current))
        return fields


def build_line(fields, delimiter=","):
        "يبني سطر CSV من قيم مع اقتباس عند الحاجة."
        out = []
        for field in fields:
                field = str(field)
                if delimiter in field or '"' in field or "\n" in field:
                        field = '"' + field.replace('"', '""') + '"'
                out.append(field)
        return delimiter.join(out)


def parse_csv(text, delimiter=",", skip_header=False):
        "يحلل نص CSV متعدد الأسطر."
        rows = []
        for line in str(text).splitlines():
                if not line.strip():
                        continue
                rows.append(parse_line(line, delimiter))
        if skip_header and rows:
                rows = rows[1:]
        return rows


def rows_to_dicts(text, delimiter=","):
        "يحول صفوف CSV إلى قواميس بالترويسة."
        rows = parse_csv(text, delimiter)
        if len(rows) < 2:
                return []
        header = rows[0]
        return [dict(zip(header, row)) for row in rows[1:]]


def count_columns(text, delimiter=","):
        "أقصى عدد أعمدة في النص."
        rows = parse_csv(text, delimiter)
        return max((len(row) for row in rows), default=0)


__all__ = [
        "parse_line", "build_line", "parse_csv",
        "rows_to_dicts", "count_columns",
]
