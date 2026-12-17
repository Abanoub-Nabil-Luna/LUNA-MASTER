"""luna_toml_lite — قارئ لجزء عملي من TOML: أقسام، مفاتيح، أنواع أساسية.

يدعم: النصوص (اقتباس مفرد/مزدوج)، الأعداد الصحيحة والعشرية، الثنائي،
التواريخ كنص، المصفوفات، [أقسام] و[[جداول مصفوفة]]، والتعليقات.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _parse_scalar(raw):
    """يحلل قيمة TOML خام إلى نوع بايثون مناسب."""
    text = raw.strip()
    if not text:
        return ""
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    if text == "true":
        return True
    if text == "false":
        return False
    try:
        cleaned = text.replace("_", "")
        if _re_is_int(cleaned):
            return int(cleaned, 0)
        return float(cleaned)
    except ValueError:
        return text


def _re_is_int(text):
    body = text[1:] if text[:1] in "+-" else text
    if not body:
        return False
    if body[:2] in ("0x", "0o", "0b"):
        return True
    return body.isdigit()


def _split_top_level(text, sep=","):
    """يقسم نص مصفوفة عند الفواصل الخارجية فقط (مراعيًا الأقواس والاقتباس)."""
    parts = []
    depth = 0
    quote = None
    current = []
    for ch in text:
        if quote:
            current.append(ch)
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            current.append(ch)
            continue
        if ch == "[":
            depth += 1
            current.append(ch)
            continue
        if ch == "]":
            depth -= 1
            current.append(ch)
            continue
        if ch == sep and depth == 0:
            parts.append("".join(current))
            current = []
            continue
        current.append(ch)
    tail = "".join(current).strip()
    if tail or parts:
        parts.append(tail)
    return [part for part in parts if part.strip() != ""]


def _parse_array(raw):
    """يحلل نص مصفوفة TOML بين قوسين."""
    inner = raw.strip()[1:-1]
    if not inner.strip():
        return []
    return [_parse_value(part) for part in _split_top_level(inner)]


def _parse_value(raw):
    """يحلل قيمة عامة: مصفوفة أو عددية."""
    text = raw.strip()
    if text.startswith("[") and text.endswith("]"):
        return _parse_array(text)
    return _parse_scalar(text)


def parse_toml(text):
    """يوزع نص TOML إلى قاموس متداخل مع دعم [[جدول مصفوفة]]."""
    root = {}
    current = root
    for raw_line in (text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[[") and line.endswith("]]"):
            name = line[2:-2].strip()
            current = _open_array_table(root, name)
            continue
        if line.startswith("[") and line.endswith("]"):
            name = line[1:-1].strip()
            current = _open_table(root, name)
            continue
        if "=" not in line:
            continue
        key, _, raw_value = line.partition("=")
        key = key.strip().strip('"').strip("'")
        value_text = _strip_trailing_comment(raw_value)
        current[key] = _parse_value(value_text)
    return root


def _strip_trailing_comment(raw_value):
    """يزيل تعليق # الختامي خارج الاقتباس والأقواس."""
    depth = 0
    quote = None
    for idx, ch in enumerate(raw_value):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
        elif ch == "#" and depth == 0:
            return raw_value[:idx]
    return raw_value


def _open_table(root, dotted):
    """يفتح قسمًا بالمسار النقطي ويرجع قاموسه."""
    node = root
    for part in dotted.split("."):
        part = part.strip().strip('"')
        if part not in node or not isinstance(node[part], dict):
            node[part] = {}
        node = node[part]
    return node


def _open_array_table(root, dotted):
    """يفتح [[جدول مصفوفة]] ويرجع آخر عنصر فيه."""
    node = root
    parts = [p.strip().strip('"') for p in dotted.split(".")]
    for part in parts[:-1]:
        if part not in node or not isinstance(node[part], dict):
            node[part] = {}
        node = node[part]
    last = parts[-1]
    if last not in node or not isinstance(node[last], list):
        node[last] = []
    entry = {}
    node[last].append(entry)
    return entry


def get_toml(data, dotted_key, default=None):
    """قراءة قيمة بمسار نقطي مثل server.port."""
    node = data
    for part in dotted_key.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        else:
            return default
    return node


__all__ = ["parse_toml", "get_toml"]
