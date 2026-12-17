"""luna_yaml_lite — قارئ لجزء عملي من YAML: خرائط، قوائم، تداخل بمسافات.

يدعم: المفاتيح والقيم، القوائم بشرطة، التداخل بالإزاحة، الاقتباس،
والتعليقات. لا يدعم المراسي ولا المستندات المتعددة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _indent_of(line):
    """يرجع عدد المسافات البادئة لسطر."""
    return len(line) - len(line.lstrip(" "))


def _strip_comment(line):
    """يزيل تعليق # خارج الاقتباس."""
    quote = None
    for idx, ch in enumerate(line):
        if quote:
            if ch == quote:
                quote = None
            continue
        if ch in ("'", '"'):
            quote = ch
            continue
        if ch == "#":
            return line[:idx]
    return line


def _parse_scalar(raw):
    """يحلل قيمة خام: نص، عدد، ثنائي، null، أو نص كما هو."""
    text = raw.strip()
    if not text:
        return None
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    if text in ("null", "~", "Null", "NULL"):
        return None
    if text in ("true", "True", "yes", "on"):
        return True
    if text in ("false", "False", "no", "off"):
        return False
    try:
        return int(text.replace("_", ""))
    except ValueError:
        pass
    try:
        return float(text.replace("_", ""))
    except ValueError:
        pass
    return text


def parse_yaml(text):
    """يوزع نص YAML مبسط إلى قواميس وقوائم متداخلة."""
    lines = []
    for raw_line in (text or "").splitlines():
        stripped = _strip_comment(raw_line).rstrip()
        if stripped.strip():
            lines.append(stripped)
    value, _idx = _parse_block(lines, 0, 0)
    return value if value is not None else {}


def _parse_block(lines, start, min_indent):
    """يوزع كتلة (خريطة أو قائمة) بدءًا من start بإزاحة موحدة."""
    if start >= len(lines):
        return None, start
    block_indent = _indent_of(lines[start])
    if block_indent < min_indent:
        return None, start
    if lines[start].lstrip().startswith("- "):
        return _parse_list(lines, start, block_indent)
    return _parse_map(lines, start, block_indent)


def _parse_map(lines, start, indent):
    """يوزع خريطة مفاتيح/قيم على نفس الإزاحة."""
    result = {}
    i = start
    n = len(lines)
    while i < n:
        line = lines[i]
        current_indent = _indent_of(line)
        if current_indent < indent:
            break
        if current_indent > indent:
            i += 1
            continue
        content = line.strip()
        if content.startswith("- "):
            break
        if ":" not in content:
            i += 1
            continue
        key, _, raw_value = content.partition(":")
        key = key.strip().strip('"').strip("'")
        raw_value = raw_value.strip()
        if raw_value:
            result[key] = _parse_scalar(raw_value)
            i += 1
        else:
            child, i = _parse_block(lines, i + 1, indent + 1)
            result[key] = child if child is not None else None
    return result, i


def _parse_list(lines, start, indent):
    """يوزع قائمة عناصر بشرطة على نفس الإزاحة."""
    result = []
    i = start
    n = len(lines)
    while i < n:
        line = lines[i]
        if _indent_of(line) < indent:
            break
        content = line.strip()
        if not content.startswith("- ") and content != "-":
            break
        item_text = content[2:].strip() if content != "-" else ""
        if item_text and ":" in item_text and not item_text.startswith(("'", '"')):
            key, _, raw_value = item_text.partition(":")
            entry = {}
            key = key.strip()
            raw_value = raw_value.strip()
            if raw_value:
                entry[key] = _parse_scalar(raw_value)
                i += 1
            else:
                child, i = _parse_block(lines, i + 1, indent + 2)
                entry[key] = child
            while i < n and _indent_of(lines[i]) > indent:
                sub_map, i = _parse_map(lines, i, _indent_of(lines[i]))
                entry.update(sub_map)
            result.append(entry)
        elif item_text:
            result.append(_parse_scalar(item_text))
            i += 1
        else:
            child, i = _parse_block(lines, i + 1, indent + 1)
            result.append(child)
    return result, i


def get_yaml(data, dotted_key, default=None):
    """قراءة قيمة بمسار نقطي مع فهارس مثل items.0.name."""
    node = data
    for part in dotted_key.split("."):
        if isinstance(node, dict) and part in node:
            node = node[part]
        elif isinstance(node, list) and part.lstrip("-").isdigit():
            idx = int(part)
            if -len(node) <= idx < len(node):
                node = node[idx]
            else:
                return default
        else:
            return default
    return node


__all__ = ["parse_yaml", "get_yaml"]
