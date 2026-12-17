"""luna_toml_write — مجموعة فرعية من TOML: قراءة وكتابة.

أقسام ومفاتيح نصية وأرقام ومنطقية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _quote(value):
    "يقتبس نصًا لصيغة TOML."
    return "\"" + str(value).replace("\\", "\\\\").replace("\"", "\\\"") + "\""


def _format_value(value):
    "ينسق قيمة إلى TOML."
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (int, float)):
        return str(value)
    return _quote(value)


def dumps(data, sort_keys=False):
    "يصيغ قاموسًا هرميًا مستويين إلى TOML."
    lines = []
    scalars = {k: v for k, v in data.items() if not isinstance(v, dict)}
    tables = {k: v for k, v in data.items() if isinstance(v, dict)}
    scalar_keys = sorted(scalars) if sort_keys else list(scalars)
    for key in scalar_keys:
        lines.append(str(key) + " = " + _format_value(scalars[key]))
    table_keys = sorted(tables) if sort_keys else list(tables)
    for table in table_keys:
        if lines:
            lines.append("")
        lines.append("[" + str(table) + "]")
        items = tables[table]
        item_keys = sorted(items) if sort_keys else list(items)
        for key in item_keys:
            value = items[key]
            if isinstance(value, dict):
                raise ValueError("nesting beyond two levels: " + str(key))
            lines.append(str(key) + " = " + _format_value(value))
    return "\n".join(lines) + ("\n" if lines else "")


def loads(text):
    "يقرأ TOML فرعيًا إلى قاموس."
    data = {}
    current = data
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip()
            if not section:
                raise ValueError("empty table name")
            current = data.setdefault(section, {})
            continue
        key, sep, value = line.partition("=")
        if not sep:
            raise ValueError("line without '=': " + raw_line)
        current[key.strip().strip('"')] = _parse_value(value.strip())
    return data


def _parse_value(text):
    "يفسر قيمة TOML فرعية."
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        if not inner:
            return []
        return [_parse_value(part.strip()) for part in _split_array(inner)]
    if text.startswith("\"") and text.endswith("\"") and len(text) >= 2:
        body = text[1:-1]
        return body.replace("\\\"", "\"").replace("\\\\", "\\")
    low = text.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return float(text)
    except ValueError:
        pass
    raise ValueError("unparsable value: " + text)


def _split_array(inner):
    "يقسم عناصر مصفوفة على فواصل خارج الاقتباس."
    parts = []
    current = []
    in_quotes = False
    escaped = False
    for ch in inner:
        if escaped:
            current.append(ch)
            escaped = False
            continue
        if ch == "\\":
            current.append(ch)
            escaped = True
            continue
        if ch == "\"":
            in_quotes = not in_quotes
            current.append(ch)
            continue
        if ch == "," and not in_quotes:
            parts.append("".join(current))
            current = []
            continue
        current.append(ch)
    parts.append("".join(current))
    return [p for p in (part.strip() for part in parts) if p]


def roundtrip_ok(text):
    "فحص قراءة-كتابة-قراءة."
    data = loads(text)
    return loads(dumps(data)) == data


def get(data, dotted):
    "قراءة مفتاح بنقاط: section.key."
    parts = str(dotted).split(".")
    node = data
    for part in parts:
        if not isinstance(node, dict) or part not in node:
            raise KeyError(dotted)
        node = node[part]
    return node


__all__ = [
    "dumps", "loads", "roundtrip_ok", "get",
]
